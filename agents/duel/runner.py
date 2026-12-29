"""Keeps the duel running until told to stop.

    python -m duel start  --state DIR [--config FILE] [--foreground]
    python -m duel stop   --state DIR
    python -m duel status --state DIR
    python -m duel report --state DIR
"""
import argparse
import fcntl
import json
import os
import signal
import subprocess
import sys
import time

from . import config
from .budget import Budget
from .engine import Duel, knowledge
from .env import make_env
from .sinks import make_sink


def save_json(path, data):
    """Either the old or the new file survives a crash, never half of one."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def folder_mb(path):
    return sum(os.path.getsize(os.path.join(d, n)) for d, _, names in os.walk(path) for n in names) / 1e6


class Runner:
    def __init__(self, state, cfg, make_duel=None):
        os.makedirs(state, exist_ok=True)
        self.state, self.cfg = state, cfg
        self.p = {n: os.path.join(state, f) for n, f in
                  {"check": "checkpoint.json", "metrics": "metrics.jsonl", "status": "status.json", "stop": "STOP", "lock": "lock", "false": os.path.join("truth", "falsifications.jsonl")}.items()}
        self.lock = open(self.p["lock"], "w")
        for tries in range(10):        # `status` holds this lock for a moment
            try:
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                time.sleep(.1)
        else:
            raise SystemExit("already running for this state folder")
        self.run_id = os.path.basename(os.path.abspath(state))
        env = make_env(cfg["environment"], cfg["seed"], cfg["world"])
        self.duel = (make_duel or Duel)(cfg, env)
        lim = cfg["limits"]
        self.budget = Budget(lim["max_cost_usd_per_day"], lim["max_cost_usd_total"])
        self.sink = make_sink(state, self.run_id, cfg)
        self.duel.sink = self.sink
        self.stopping, self.note = False, ""
        self._resume()

    def _resume(self):
        saved = read_json(self.p["check"]) if os.path.exists(self.p["check"]) else None
        if saved:
            self.duel.restore(saved["duel"])
            self.budget.restore(saved["budget"])
        elif self.cfg["learn_from"]:
            self.duel.inherit(*knowledge(self.cfg["learn_from"]))
        # Drop chart rows and case lines written after the last checkpoint: they will be replayed.
        rows = []
        if os.path.exists(self.p["metrics"]):
            with open(self.p["metrics"], encoding="utf-8") as f:
                for line in f:
                    try:
                        r = json.loads(line)
                    except ValueError:
                        break
                    if r["window"] < self.duel.window_no:
                        rows.append(line)
        if os.path.exists(self.p["false"]):
            with open(self.p["false"], encoding="utf-8") as f:
                kept = []
                for line in f:
                    if not line.endswith("\n") or json.loads(line)["case_no"] > self.duel.cases:
                        break
                    kept.append(line)
            with open(self.p["false"] + ".tmp", "w", encoding="utf-8") as f:
                f.writelines(kept)
            os.replace(self.p["false"] + ".tmp", self.p["false"])
        tmp = self.p["metrics"] + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.writelines(rows)
        os.replace(tmp, self.p["metrics"])
        self.sink.rewind(saved["sink"] if saved else None)

    def checkpoint(self, state="running"):
        if self.duel.rows:
            with open(self.p["metrics"], "a", encoding="utf-8") as f:
                for r in self.duel.rows:
                    f.write(json.dumps(dict(r, at=time.strftime("%Y-%m-%dT%H:%M:%S%z")), ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
        if self.duel.got_through:
            if self.duel.sink:          # not above the disk limit
                os.makedirs(os.path.dirname(self.p["false"]), exist_ok=True)
                with open(self.p["false"], "a", encoding="utf-8") as f:
                    f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in self.duel.got_through)
                    f.flush()
                    os.fsync(f.fileno())
            self.duel.got_through = []
        mark = self.sink.flush()
        if hasattr(self.duel.officer, "summary"):
            save_json(os.path.join(self.state, "rules.json"), {"audits_seen": self.duel.officer.seen, "rules": self.duel.officer.summary(),
                                                               "log": self.duel.officer.log})
        save_json(self.p["check"], {"duel": self.duel.dump(), "budget": self.budget.dump(), "sink": mark, "config": self.cfg})
        save_json(os.path.join(self.state, "learned.json"), self.duel.learned())
        if self.duel.rows:
            self.last = self.duel.rows[-1]
            self.duel.rows = []
        used = folder_mb(self.state)
        if used > self.cfg["limits"]["max_disk_mb"] and self.duel.sink:
            self.duel.sink, self.note = None, "disk limit reached: cases are no longer recorded"
        self.write_status(state, used)

    last = None

    def write_status(self, state, used=None):
        last = self.last or {}
        save_json(self.p["status"], {
            "state": state, "pid": os.getpid(), "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "run_id": self.run_id,
            "environment": self.duel.env.name, "recording_to": self.sink.name, "cases": self.duel.cases, "earlier_runs": self.duel.before["runs"],
            "campaigns_won_by_customer": self.duel.campaign - 1, "current_attempt": self.duel.attempt,
            "customer_win_rate": last.get("customer_win_rate"), "false_reject_rate": last.get("false_reject_rate"),
            "spent_usd": self.budget.spent, "disk_mb": round(used, 1) if used is not None else None, "note": self.note})

    def run(self):
        for s in (signal.SIGTERM, signal.SIGINT):
            signal.signal(s, lambda *_: setattr(self, "stopping", True))
        lim, every = self.cfg["limits"], self.cfg["checkpoint_every"]
        speed, end = lim["max_cases_per_second"], "stopped"
        self.write_status("running")
        saved, t0, c0, looked = self.duel.cases, time.monotonic(), self.duel.cases, 0.0
        while True:
            now = time.monotonic()
            if now - looked > .5:
                looked = now
                self.stopping = self.stopping or os.path.exists(self.p["stop"])
            # Free agents first play on to the end of the current batch at full speed (well
            # under a second), so batches always end at the same places.
            if self.stopping and (self.duel.cases == saved or self.duel.next_cost() > 0):
                break
            verdict = self.budget.check(self.duel.next_cost())
            if verdict == "stop":
                end, self.note = "stopped_cost_limit", "cost limit reached"
                break
            if verdict == "wait":
                if self.note != "waiting for tomorrow: daily cost limit reached":
                    self.note = "waiting for tomorrow: daily cost limit reached"
                    self.checkpoint("paused_cost_limit")
                    saved = self.duel.cases
                time.sleep(1)
                t0, c0 = time.monotonic(), self.duel.cases
                continue
            if self.note.startswith("waiting"):
                self.note = ""
            if lim["max_cases"] and self.duel.cases >= lim["max_cases"]:
                end = "finished_case_limit"
                break
            self.duel.step()
            self.budget.add(self.duel.take_cost())
            # A paid agent's spending must survive a crash, so it is saved after every turn.
            if self.duel.cases - saved >= every or self.duel.next_cost() > 0:
                self.checkpoint()
                saved = self.duel.cases
            if speed and not self.stopping:
                ahead = (self.duel.cases - c0) / speed - (time.monotonic() - t0)
                if ahead > 0:
                    time.sleep(min(ahead, 1))
        self.checkpoint(end)
        self.sink.close()
        return end


def main(argv=None):
    ap = argparse.ArgumentParser(prog="duel", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["start", "serve", "stop", "status", "report"])
    ap.add_argument("--state", required=True, help="folder on the server's own disk")
    ap.add_argument("--config")
    ap.add_argument("--foreground", action="store_true")
    a = ap.parse_args(argv)
    stop = os.path.join(a.state, "STOP")
    if a.command == "start":
        os.makedirs(a.state, exist_ok=True)
        if os.path.exists(stop):
            os.remove(stop)
        if not a.foreground:
            cfg = ["--config", os.path.abspath(a.config)] if a.config else []
            config.load(a.config)      # fail here, not in the background
            log = open(os.path.join(a.state, "duel.log"), "a")
            p = subprocess.Popen([sys.executable, "-m", "duel", "serve", "--state", os.path.abspath(a.state)] + cfg,
                                 stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True,
                                 cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            path = os.path.join(a.state, "status.json")
            for _ in range(200):       # wait until the loop itself reports in
                if p.poll() is not None or (os.path.exists(path) and read_json(path)["pid"] == p.pid):
                    break
                time.sleep(.1)
            if p.poll():
                raise SystemExit(f"did not start, see {log.name}")
            print(f"started, pid {p.pid}")
            return
    if a.command in ("start", "serve"):
        # `serve` is for systemd: after a reboot it respects an earlier `stop`.
        if os.path.exists(stop):
            print("stopped by the owner; use `start` to run again")
            return
        print(Runner(a.state, config.load(a.config)).run())
    elif a.command == "stop":
        os.makedirs(a.state, exist_ok=True)
        open(stop, "w").close()
        print("stop requested; the loop saves and ends within about a second")
    elif a.command == "status":
        s = read_json(os.path.join(a.state, "status.json"))
        try:
            with open(os.path.join(a.state, "lock")) as f:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if s["state"] in ("running", "paused_cost_limit"):
                s["state"] = "not_running (crashed or killed; `start` continues from the last checkpoint)"
        except OSError:
            pass
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        from .report import write_report
        print(write_report(a.state))
