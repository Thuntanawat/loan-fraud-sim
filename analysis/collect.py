"""รันการแข่งขันซ้ำแล้วเก็บทุกใบสมัคร (ไม่สุ่มทิ้ง) ลงฐานข้อมูล knowledge เพื่อใช้วิเคราะห์

    python3 collect.py --out /var/tmp/loan-analysis --cases 100000

arm duel  = ลูกค้าที่เรียนรู้ กับ เจ้าหน้าที่ที่เรียนรู้ (ใช้ agent ปัจจุบันใน agents/)
arm probe = ลูกค้าที่สุ่มวิธีทุจริตเท่า ๆ กัน กับ เจ้าหน้าที่ที่เรียนรู้ ใช้ดูวิธีที่ลูกค้าในแขน duel เลิกใช้ไปแล้ว
--out ต้องอยู่บนดิสก์ของเครื่อง ไม่ใช่โฟลเดอร์เครือข่าย และฐานข้อมูลมีเฉลย ห้ามให้ agent เจ้าหน้าที่อ่าน
"""
import argparse
import hashlib
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path


def code_hash(root):
    h = hashlib.sha256()
    for d in ("agents/duel", "simulation"):
        for p in sorted((root / d).rglob("*")):
            if p.suffix in (".py", ".yaml") and "tests" not in p.parts:
                h.update(p.relative_to(root).as_posix().encode() + p.read_bytes())
    return h.hexdigest()[:12]


def one(job):
    root, out, arm, seed, cases, extra = job
    sys.path.insert(0, str(root / "agents"))
    from duel import config
    from duel.runner import Runner
    cfg = config.merge(config.DEFAULTS, {"environment": "loansim", "record_to": "knowledge", "seed": seed,
                                         "limits": {"max_cases_per_second": 0, "max_cases": cases, "max_disk_mb": 100000}})
    cfg = config.merge(cfg, extra)
    make = None
    if arm == "probe":
        from duel.customer import RandomCustomer
        from duel.engine import Duel
        make = lambda c, env: Duel(c, env, customer=RandomCustomer(c["customer"]))
    state = out / f"{arm}-s{seed}"
    r = Runner(str(state), cfg, make_duel=make)
    r.sink.keep = None      # เก็บทุกใบ น้ำหนักของทุกแถวจึงเป็น 1
    end = r.run()
    (state / "checkpoint.json").unlink(missing_ok=True)
    return f"{state.name}: {end}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="โฟลเดอร์ loan-sim")
    ap.add_argument("--cases", type=int, default=100000)
    ap.add_argument("--seeds", type=int, nargs="+", default=[100, 101, 102])
    ap.add_argument("--arms", nargs="+", default=["duel", "probe"], choices=["duel", "probe"])
    ap.add_argument("--learn-from", help="learned.json ของรอบก่อน ให้ agent เรียนต่อ")
    ap.add_argument("--config", help='ค่าที่ต่างจากค่าเริ่มต้น เป็น JSON เช่น {"officer": {"kind": "adaptive"}}', default="{}")
    a = ap.parse_args()
    extra = json.loads(a.config) | ({"learn_from": str(Path(a.learn_from).resolve())} if a.learn_from else {})
    root, out = a.root.resolve(), a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.glob("*/knowledge.db")):
        raise SystemExit(f"{out} มีผลเดิมอยู่แล้ว ใช้โฟลเดอร์ใหม่ เพื่อไม่ให้ผลของ agent คนละรุ่นปนกัน")
    jobs = [(root, out, arm, s, a.cases, extra) for arm in a.arms for s in a.seeds]
    with Pool(min(len(jobs), os.cpu_count())) as p:
        for line in p.imap_unordered(one, jobs, chunksize=1):
            print(line, flush=True)
    (out / "manifest.json").write_text(json.dumps(
        {"code_hash": code_hash(root), "cases": a.cases, "seeds": a.seeds, "arms": a.arms, "learn_from": bool(a.learn_from), "config": json.loads(a.config)}, indent=1))
