"""Do the agents really learn? Each side against a fixed opponent and against each other.

    python -m duel.evaluate --out FILE [--cases 40000] [--seeds 3] [--config FILE]
Results are measured on the second half of each run, after the learning phase.
"""
import argparse
import json
from multiprocessing import Pool

from . import config
from .customer import LearningCustomer, RandomCustomer
from .engine import Duel
from .inventor import InventiveCustomer
from .officer import LearningOfficer, RuleOfficer
from .preventive import PreventiveOfficer
from .rewarded import RewardedOfficer
from .rules import RuleMakingOfficer

CUSTOMERS = {"random": RandomCustomer, "learning": LearningCustomer, "inventive": InventiveCustomer}
OFFICERS = {"fixed_rules": RuleOfficer, "learning": LearningOfficer, "rule_maker": RuleMakingOfficer, "rewarded": RewardedOfficer, "preventive": PreventiveOfficer}


def one(job):
    cfg, cust, off, seed, cases = job
    cfg = dict(cfg, seed=seed)
    d = Duel(cfg, customer=CUSTOMERS[cust](cfg["customer"]), officer=OFFICERS[off](cfg["officer"]))
    while d.cases < cases:
        d.step()
    r = d.rows[len(d.rows) // 2:]
    s = lambda k: sum(x[k] for x in r)
    return {"environment": d.env.name, "customer": cust, "officer": off, "seed": seed,
            "customer_win_rate": s("fraud_approved") / max(1, s("fraud")),
            "fraud_approved_with_gain_rate": s("fraud_approved_gain") / max(1, s("fraud")),
            "exam": [{k: x[k] for k in x if k.startswith("exam_")} | {"cases": x["total_cases"]} for x in d.rows if "exam_fraud" in x],
            "by_fifth": [sum(x["fraud_approved"] for x in g) / max(1, sum(x["fraud"] for x in g)) for g in
                         (d.rows[len(d.rows) * i // 5:len(d.rows) * (i + 1) // 5] for i in range(5))],
            "false_reject_rate": s("false_reject") / max(1, s("honest_eligible")),
            "false_alarm_rate": s("false_alarm") / max(1, s("honest_eligible")),
            "customer_points_per_attempt": s("customer_points") / max(1, s("attempts")),
            "officer_points_per_100_cases": s("officer_points") / max(1, s("cases")) * 100,
            "illicit_thb_per_attempt": s("illicit_thb") / max(1, s("attempts")),
            "check_cost_thb_per_case": s("check_cost_thb") / max(1, s("cases"))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", type=int, default=50000)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--config")
    ap.add_argument("--customers", nargs="+", choices=CUSTOMERS, default=["learning", "inventive"])
    ap.add_argument("--officers", nargs="+", choices=OFFICERS, default=["fixed_rules", "learning", "rule_maker", "rewarded", "preventive"])
    a = ap.parse_args()
    cfg = config.load(a.config)
    jobs = [(cfg, c, o, 100 + s, a.cases) for c in a.customers for o in a.officers for s in range(a.seeds)]
    with Pool() as p:
        runs = p.map(one, jobs, chunksize=1)
    out = []
    for c in a.customers:
        for o in a.officers:
            g = [r for r in runs if r["customer"] == c and r["officer"] == o]
            row = {"customer": c, "officer": o, "environment": g[0]["environment"], "seeds": len(g), "cases_each": a.cases}
            for k in ("customer_win_rate", "fraud_approved_with_gain_rate", "false_reject_rate", "false_alarm_rate", "customer_points_per_attempt", "officer_points_per_100_cases", "illicit_thb_per_attempt", "check_cost_thb_per_case"):
                v = [r[k] for r in g]
                row[k], row[k + "_min"], row[k + "_max"] = sum(v) / len(v), min(v), max(v)
            row["runs"] = [{k: r[k] for k in ("seed", "customer_win_rate", "by_fifth", "exam")} for r in g]
            out.append(row)
            print(f"{c:9s} {o:12s} fraud approved {row['customer_win_rate']:.1%} ({row['customer_win_rate_min']:.1%}-{row['customer_win_rate_max']:.1%})"
                  f"  honest refused {row['false_reject_rate']:.1%}, as suspects {row['false_alarm_rate']:.1%}  illicit THB/attempt {row['illicit_thb_per_attempt']:,.0f}  points/100 cases {row['officer_points_per_100_cases']:.1f}  checks {row['check_cost_thb_per_case']:.0f} THB")
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
