"""Do the agents really learn? Each side against a fixed opponent and against each other.

    python -m duel.evaluate --out FILE [--cases 40000] [--seeds 3] [--config FILE]
Results are measured on the second half of each run, after the learning phase.

    python -m duel.evaluate --out FILE --scenarios normal recession recession_no_motive start_fresh [--older FILE]
compares situations instead, with today's two agents. carry_on needs --older, the learned.json or checkpoint.json
of an earlier run, and is measured by fifths, since what was learned earlier matters most at the start.
"""
import argparse
import json
from multiprocessing import Pool

from . import config
from .customer import LearningCustomer, RandomCustomer
from .engine import Duel, knowledge
from .inventor import InventiveCustomer
from .motive import MotivatedCustomer
from .officer import LearningOfficer, RuleOfficer
from .preventive import PreventiveOfficer
from .prudent import PrudentOfficer
from .rewarded import RewardedOfficer
from .rules import RuleMakingOfficer

CUSTOMERS = {"random": RandomCustomer, "learning": LearningCustomer, "inventive": InventiveCustomer, "motivated": MotivatedCustomer}
OFFICERS = {"fixed_rules": RuleOfficer, "learning": LearningOfficer, "rule_maker": RuleMakingOfficer, "rewarded": RewardedOfficer, "preventive": PreventiveOfficer, "prudent": PrudentOfficer}

SCENARIOS = {"start_fresh": {}, "carry_on": {}, "normal": {"world": "v3_normal"}, "recession": {"world": "v3_recession"},
             "recession_no_motive": {"world": "v3_recession", "customer": {"motive": {"squeeze_weight": 0.0, "recession_weight": 0.0}}}}
# name: (counted, out of)
RATES = {"customer_win_rate": ("fraud_approved", "fraud"), "fraud_approved_with_gain_rate": ("fraud_approved_gain", "fraud"),
         "false_reject_rate": ("false_reject", "honest_eligible"), "false_alarm_rate": ("false_alarm", "honest_eligible"),
         "customer_points_per_attempt": ("customer_points", "attempts"), "officer_points_per_case": ("officer_points", "cases"),
         "illicit_thb_per_attempt": ("illicit_thb", "attempts"), "check_cost_thb_per_case": ("check_cost_thb", "cases"),
         "attempts_per_win": ("win_attempts", "wins"), "fraud_share": ("fraud", "cases")}
LOAN_RATES = {"default_rate": ("defaults", "loans"), "default_rate_honest": ("defaults_honest", "loans_honest"),
              "strategic_rate": ("defaults_strategic", "loans"), "good_payers_refused_rate": ("good_payers_refused", "good_payers"),
              "bad_payers_refused_rate": ("bad_payers_refused", "bad_payers"), "credit_loss_rate": ("credit_loss_thb", "lent_thb"),
              "profit_thb_per_case": ("profit_thb", "cases"), "loans_per_case": ("loans", "cases")}


def rates(rows):
    s = lambda k: sum(x[k] for x in rows)
    return {k: s(a) / max(1, s(b)) for k, (a, b) in {**RATES, **(LOAN_RATES if s("loans") else {})}.items()}


def one(job):
    cfg, cust, off, seed, cases, older = job
    cfg = dict(cfg, seed=seed)
    d = Duel(cfg, customer=CUSTOMERS[cust](cfg["customer"]), officer=OFFICERS[off](cfg["officer"]))
    if older:
        d.inherit(*knowledge(older))
    while d.cases < cases:
        d.step()
    who = {}
    for x in d.rows[len(d.rows) // 2:]:
        for k, v in x["by_who"].items():
            n = who.setdefault(k, {"attempts": 0, "wins": 0, "illicit_thb": 0})
            for q in n:
                n[q] += v[q]
    fifths = [rates(d.rows[len(d.rows) * i // 5:len(d.rows) * (i + 1) // 5]) for i in range(5)]
    return {"environment": d.env.name, "customer": cust, "officer": off, "seed": seed, **rates(d.rows[len(d.rows) // 2:]), "by_who": who,
            "exam": [{k: x[k] for k in x if k.startswith("exam_")} | {"cases": x["total_cases"]} for x in d.rows if "exam_fraud" in x],
            "by_fifth": [p["customer_win_rate"] for p in fifths], "fifths": fifths}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", type=int, default=50000)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--config")
    ap.add_argument("--customers", nargs="+", choices=CUSTOMERS, default=["motivated"])
    ap.add_argument("--officers", nargs="+", choices=OFFICERS, default=["fixed_rules", "learning", "rule_maker", "rewarded", "preventive", "prudent"])
    ap.add_argument("--scenarios", nargs="+", choices=SCENARIOS)
    ap.add_argument("--older")
    a = ap.parse_args()
    if a.scenarios and "carry_on" in a.scenarios and not a.older:
        ap.error("carry_on needs --older")
    cfg = config.load(a.config)
    if a.scenarios:
        pairs = [(dict(scenario=n), config.merge(cfg, SCENARIOS[n]), cfg["customer"]["kind"], cfg["officer"]["kind"], a.older if n == "carry_on" else None) for n in a.scenarios]
    else:
        pairs = [({}, cfg, c, o, None) for c in a.customers for o in a.officers]
    jobs = [(c, cust, off, 100 + s, a.cases, older) for _, c, cust, off, older in pairs for s in range(a.seeds)]
    with Pool() as p:
        runs = p.map(one, jobs, chunksize=1)
    out = []
    for i, (label, _, cust, off, _) in enumerate(pairs):
        g = runs[i * a.seeds:(i + 1) * a.seeds]
        row = {**label, "customer": cust, "officer": off, "environment": g[0]["environment"], "seeds": len(g), "cases_each": a.cases}
        for k in {**RATES, **LOAN_RATES}:
            v = [r[k] for r in g if k in r]
            if v:
                row[k], row[k + "_min"], row[k + "_max"] = sum(v) / len(v), min(v), max(v)
        row["runs"] = [{k: r[k] for k in ("seed", "customer_win_rate", "by_fifth", "fifths", "by_who", "exam")} for r in g]
        out.append(row)
        print(label.get("scenario", f"{cust} {off}"), " ".join(f"{k} {row[k]:.3g} ({row[k + '_min']:.3g}-{row[k + '_max']:.3g})" for k in {**RATES, **LOAN_RATES} if k in row), flush=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
