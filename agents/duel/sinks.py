"""Where sampled cases are saved: the knowledge database, or plain JSONL without it."""
import json
import os
import sys
import zlib


def _clean(truth, extra):
    truth = {k: v for k, v in truth.items() if not k.startswith("_")}
    truth["agent"] = extra       # kept with the hidden truth: it would give fraud away
    return truth


class JsonlSink:
    """Officer view and hidden truth go to separate files, as DATA_FORMAT.md asks."""
    name = "jsonl"

    def __init__(self, folder, share):
        self.share = share
        self.files = {}
        for name in ("officer/applications", "officer/verifications", "officer/decisions", "truth/ground_truth"):
            path = os.path.join(folder, name + ".jsonl")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            self.files[name] = open(path, "a", encoding="utf-8")

    def write(self, app, truth, vers, decisions, extra):
        if zlib.crc32(app["application_id"].encode()) / 2**32 >= self.share:
            return

        def put(name, rows):
            for r in rows:
                self.files[name].write(json.dumps(r, ensure_ascii=False) + "\n")
        put("officer/applications", [app])
        put("officer/verifications", vers)
        put("officer/decisions", decisions)
        put("truth/ground_truth", [_clean(truth, extra)])

    def flush(self):
        """Returns file sizes, so a restart can cut off what the last checkpoint did not cover."""
        for f in self.files.values():
            f.flush()
            os.fsync(f.fileno())
        return {k: f.tell() for k, f in self.files.items()}

    def rewind(self, mark):
        for k, f in self.files.items():
            f.truncate((mark or {}).get(k, 0))
            f.seek(0, os.SEEK_END)

    def close(self):
        for f in self.files.values():
            f.close()


class KnowledgeSink:
    """Writes through loan-sim/knowledge/loankb, which samples by result and stores the weights.

    A batch is named after the first case it holds. The runner always ends batches
    at the same places, so one that is replayed after a crash is recognised and skipped."""
    name = "knowledge"

    def __init__(self, folder, run_id, cfg):
        here = os.path.dirname(os.path.abspath(__file__))
        sys.path.append(os.path.abspath(os.path.join(here, "..", "..", "knowledge")))
        from loankb import KnowledgeDB
        from loankb.db import DEFAULT_KEEP
        self.db, self.run_id, self.keep = KnowledgeDB(os.path.join(folder, "knowledge.db")), run_id, DEFAULT_KEEP
        self.db.start_run(run_id, is_sample=False, config=cfg)
        self.batch = []

    def write(self, app, truth, vers, decisions, extra):
        truth = {k: v for k, v in truth.items() if not k.startswith("_")}
        truth.update(agent_version=extra["customer"], episode_no=extra["campaign"] if truth["is_fraud"] else None,
                     attempt_no=extra["attempt"])
        outcome = {"application_id": app["application_id"], "eligible_on_truth": bool(extra["eligible"])}
        case = {"application": app, "verifications": vers, "decisions": decisions, "truth": truth, "outcome": outcome}
        if extra.get("declined"):
            outcome["offer_accepted"] = False
        if extra["repayment"]:
            seen, hidden = extra["repayment"]
            ok = extra["approved"]
            outcome.update(would_default=seen["defaulted"], default_type=hidden["default_type"], defaulted=ok and seen["defaulted"],
                           **{k: hidden[k] if ok else 0 for k in ("credit_loss_thb", "kept_thb", "profit_thb")})
            if ok:
                case["repayment"] = seen
        self.batch.append(case)

    def flush(self):
        if self.batch:
            self.db.record_batch(self.run_id, "from-" + self.batch[0]["application"]["application_id"], self.batch, keep=self.keep)
            self.batch = []
        return {}

    def rewind(self, mark):
        pass

    def close(self):
        self.db.close()


def make_sink(folder, run_id, cfg):
    kind = cfg["record_to"]
    if kind == "jsonl":
        return JsonlSink(folder, cfg["record_share"])
    try:
        return KnowledgeSink(folder, run_id, cfg)
    except ImportError:
        if kind == "knowledge":
            raise
        return JsonlSink(folder, cfg["record_share"])
