"""หน้า monitoring: python3 server.py แล้วเปิด http://127.0.0.1:8080
ใช้เฉพาะ Python 3.9+ ไม่ต้องติดตั้งอะไรเพิ่ม อ่านข้อมูลอย่างเดียว ไม่เขียนทับ"""
import argparse, json, threading, time
from collections import deque
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import reports
from reader import FILES, DbReader, RunReader, history_files, read_compare, read_exams, read_history, read_points, read_rules

HERE = Path(__file__).resolve().parent
PAGE = 4000


class Store:
    def __init__(self, args, cfg):
        self.args, self.cfg, self.lock = args, cfg, threading.Lock()
        self.epoch, self.reader, self.run, self.error = int(time.time()), None, None, None
        self.queue = deque()
        self.side, self.side_v, self.prog = {}, None, (None, 0, None)
        self.reset()

    def reset(self):
        self.rows, self.seq = deque(maxlen=self.cfg["keep_rounds"]), 0
        self.tot = dict.fromkeys(("n", "fraud", "amt", "amt_fraud", "amt_var"), 0)

    def pick(self):
        """คืน (โฟลเดอร์, เป็นตัวอย่างหรือไม่) โดยใช้ run ล่าสุดที่มีผลลัพธ์แล้ว"""
        a = self.args
        if a.source in ("auto", "db"):
            if a.db and Path(a.db).exists():
                return Path(a.db), False
            if a.source == "db":
                return None, False
        if a.source != "sample":
            root = Path(a.runs)
            if (root / FILES["out"]).exists():
                return root, False
            runs = [d for d in root.glob("*") if (d / FILES["out"]).exists()] if root.exists() else []
            if runs:
                return max(runs, key=lambda d: (d / FILES["out"]).stat().st_mtime), False
            if a.source == "runs":
                return None, False
        d = HERE / "sample_run"
        if not (d / FILES["out"]).exists():
            import make_sample
            make_sample.main(d)
        return d, True

    def add(self, rows):
        for r in rows:
            self.seq += 1
            r["s"] = self.seq
            self.rows.append(r)
            self.tot["n"] += 1
            self.tot["fraud"] += r["fraud"]
            w = r.get("w", 1)   # ถ้าสุ่มเก็บ ยอดรวมเป็นค่าประมาณ amt_var คือความแปรปรวนจากการสุ่ม
            self.tot["amt"] += w * r["amt"]
            self.tot["amt_fraud"] += w * r["amt"] * r["fraud"]
            self.tot["amt_var"] += w * (w - 1) * r["amt"] ** 2

    def step(self):
        d, sample = self.pick()
        with self.lock:
            if d != self.run or (self.reader and self.reader.truncated()):
                self.run, self.sample, self.replay, self.epoch = d, sample, sample, self.epoch + 1
                self.reader = None if not d else DbReader(d, self.cfg) if d.is_file() else RunReader(d, self.cfg)
                if isinstance(self.reader, DbReader):
                    self.sample = self.reader.sample
                self.queue.clear()
                self.reset()
                if self.replay:
                    self.queue.extend(self.reader.poll())
                    self.t0, self.shown = time.time(), 0
            if not self.reader:
                return
            if self.replay:   # เล่นไฟล์ตัวอย่างทีละรอบให้เห็นหน้าจอขยับ
                want = self.cfg["sample_start"] + int((time.time() - self.t0) * self.cfg["sample_per_second"])
                k = min(len(self.queue), want - self.shown)
                self.add([self.queue.popleft() for _ in range(k)])
                self.shown += k
            else:
                self.add(self.reader.poll())
                if isinstance(self.reader, DbReader):
                    self.tot["n"], self.tot["fraud"] = self.reader.total()

    def load_side(self):
        """ไฟล์ที่ duel เขียนไว้ข้างฐานข้อมูล: กฎของเจ้าหน้าที่ และคะแนน reward"""
        folder = Path(self.args.state) if self.args.state else self.run.parent if self.run and self.run.is_file() else None
        files = {"rules": (read_rules, "rules.json"), "points": (read_points, "metrics.jsonl"), "exams": (read_exams, "evaluation.json"),
                 "compare": (read_compare, "evaluation.json"), "scenes": (read_compare, "economy.json")}
        at = {k: folder / name for k, (_, name) in files.items() if folder and (folder / name).exists()}
        old = history_files(self.args.reports)
        v = "|".join(str(p.stat().st_mtime_ns) for p in [*at.values(), *old.values()]) or "0"
        # ความก้าวหน้าคำนวณจากทุกเคส จึงทำใหม่ไม่เกินนาทีละครั้ง
        at_seq, now = (self.epoch, self.seq), time.time()
        if at_seq[0] != (self.prog[0] or (0,))[0] or (at_seq != self.prog[0] and now - self.prog[1] > 60):
            self.prog = at_seq, now, {"progress": self.reader.progress(), "rings": self.reader.rings()} if isinstance(self.reader, DbReader) else {}
        v += f"|{self.prog[0]}"
        if v != self.side_v:
            side = {**{k: files[k][0](p) for k, p in at.items()}, **(self.prog[2] or {}),
                    "history": read_history(self.args.reports, self.cfg.get("history_notes"), at.get("points"))}
            with self.lock:
                self.side, self.side_v = side, v

    def loop(self):
        while True:
            try:
                self.step()
                self.load_side()
                self.error = None
            except Exception as e:  # ข้อมูลผิดรูปแบบต้องเห็นบนหน้าจอ ไม่ใช่เงียบ
                self.error = f"{type(e).__name__}: {e}"
            time.sleep(1)

    def since(self, epoch, after, side_v):
        with self.lock:
            if epoch != self.epoch:
                after = 0
            rows = [r for r in self.rows if r["s"] > after] if after < self.seq else []
            return {"epoch": self.epoch, "sample": bool(self.run) and self.sample,
                    "source": self.run.name if self.run else None, "error": self.error,
                    "bad_lines": self.reader.bad_lines if self.reader else 0,
                    "totals": self.tot, "last": self.seq, "keep": self.cfg["keep_rounds"],
                    "thresholds": self.cfg["thresholds"], "rounds": rows[:PAGE], "side_v": self.side_v,
                    **({"side": self.side} if side_v != self.side_v else {})}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", choices=["auto", "db", "runs", "sample"], default="auto",
                   help="auto = ฐานข้อมูล, ถ้าไม่มีใช้ไฟล์ runs, ถ้าไม่มีใช้ข้อมูลตัวอย่าง")
    p.add_argument("--runs", default=HERE.parent / "simulation" / "runs", help="โฟลเดอร์ runs หรือโฟลเดอร์ run เดียว")
    p.add_argument("--db", help="ไฟล์ฐานข้อมูล knowledge (SQLite) บนดิสก์ของเครื่องนี้")
    p.add_argument("--state", help="โฟลเดอร์ที่มี rules.json และ metrics.jsonl ของ duel (ปกติใช้โฟลเดอร์เดียวกับ --db)")
    p.add_argument("--reports", default=HERE.parent, help="โฟลเดอร์ loan-sim ที่มีรายงานสำหรับเมนู และผลของรุ่นก่อน ๆ")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    a = p.parse_args()
    if a.source == "db" and not a.db:
        p.error("--source db ต้องระบุ --db ด้วย")
    store = Store(a, json.loads((HERE / "config.json").read_text(encoding="utf-8")))
    threading.Thread(target=store.loop, daemon=True).start()

    class H(SimpleHTTPRequestHandler):
        def __init__(self, *x, **k):
            super().__init__(*x, directory=str(HERE / "web"), **k)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path.startswith("/reports/"):
                return self.report(u.path[len("/reports/"):])
            if u.path != "/api/rounds":
                return super().do_GET()
            q = parse_qs(u.query)
            try:
                epoch, after = (int(q.get(k, ["0"])[0]) for k in ("epoch", "after"))
            except ValueError:
                return self.send_error(400)
            self.reply(json.dumps(store.since(epoch, after, q.get("side_v", [""])[0]), ensure_ascii=False))

        def report(self, name):
            items = reports.find(a.reports, store.cfg.get("reports_hide", ()))
            if name == "index.json":
                return self.reply(json.dumps(reports.index(items), ensure_ascii=False))
            for r in items:   # ส่งเฉพาะรายงานที่อยู่ในเมนู ไม่รับ path จากผู้เรียก
                if name == r["id"] + ".html":
                    return self.reply(reports.render(r), "text/html")
            self.send_error(404)

        def reply(self, text, kind="application/json"):
            body = text.encode()
            self.send_response(200)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *x):
            pass

    print(f"เปิดหน้า monitoring ที่ http://{a.host}:{a.port}  (กด Ctrl+C เพื่อหยุด)", flush=True)
    try:
        ThreadingHTTPServer((a.host, a.port), H).serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
