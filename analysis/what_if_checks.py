"""ถ้าบังคับตรวจเพิ่มทุกใบ ทุจริตลดลงจริงไหม เมื่อทั้งสองฝ่ายปรับตัวต่อได้

    python3 what_if_checks.py --out results/what_if_checks.json              # รุ่น 2 ในโลก v2 ตามผลที่เผยแพร่
    python3 what_if_checks.py --current --out results/what_if_checks-now.json # agent และโลกตามค่าเริ่มต้นปัจจุบัน
"""
import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ARMS = {"เดิม": [], "ตรวจตัวตนทุกใบ": ["identity_check"],
        "ตรวจตัวตน นายจ้าง รายได้ ทุกใบ": ["identity_check", "employer_callback", "income_crosscheck"]}

V2 = {"world": "v2", "customer": {"reward_approved": 0.2, "reward_illicit": 0.8}, "officer": {"kind": "rules"}}


def one(job):
    root, arm, seed, cases, over = job
    sys.path.insert(0, str(root / "agents"))
    from duel import config
    from duel.engine import Duel
    d = Duel(config.merge(config.DEFAULTS, {**over, "environment": "loansim", "seed": seed}))
    d.env.mandatory = list(d.env.mandatory) + ARMS[arm]
    while d.cases < cases:
        d.step()
    rows = d.rows[len(d.rows) // 2:]
    s = lambda k: sum(r[k] for r in rows)
    return {"arm": arm, "seed": seed, "fraud_approved": s("fraud_approved") / s("fraud"), "false_alarm": s("false_alarm") / s("honest_eligible"),
            "illicit_thb_per_attempt": s("illicit_thb") / s("attempts"), "check_cost_thb_per_case": s("check_cost_thb") / s("cases")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--cases", type=int, default=50000)
    ap.add_argument("--seeds", type=int, nargs="+", default=[100, 101, 102])
    ap.add_argument("--current", action="store_true", help="ใช้ agent และโลกตามค่าเริ่มต้นปัจจุบัน แทนรุ่น 2")
    a = ap.parse_args()
    with Pool() as p:
        runs = p.map(one, [(a.root.resolve(), arm, s, a.cases, {} if a.current else V2) for s in a.seeds for arm in ARMS], chunksize=1)
    a.out.write_text(json.dumps(runs, ensure_ascii=False, indent=1), encoding="utf-8")
