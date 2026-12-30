"""The officer's progress, measured with the same exam every time.

In the duel the customer keeps getting better too, so a flat win rate can hide an officer who improves.
The exam holds the opponent still: the same honest applicants and the same fraud plans, from customers
trained in other runs (exam_plans.json, three runs against the version 3 officer). A copy of the officer
sits it, without the names it has met, and learns nothing from it.
Papers are marked at one strictness: the score limit is set afterwards so that 8% of the honest are
suspected. Otherwise an officer who only became stricter would seem to have become better.
"""
import copy
import json
import os
import random

def plans(env):
    """Worlds where loans are repaid or not have their own plans, from customers trained there against the officer of the version before."""
    name = "exam_plans_v5.json" if "vehicle_ring" in env.fraud_types else "exam_plans_v3.json" if hasattr(env, "repayment") else "exam_plans.json"
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), encoding="utf-8") as f:
        return json.load(f)


SEED = 777000111       # not used by any run
SAME_STRICTNESS = .08
SAME_GOOD_REFUSED = .10


class SameCustomer:
    name = "customer_exam"
    points = 0.0

    def __init__(self, env):
        self.plans = [p if env.tactics else dict(p, tactics={}) for p in plans(env) if all(m["type"] in env.fraud_types for m in p["manipulations"])]
        self.n = 0

    def bind(self, env):
        pass

    def propose(self, rng):
        self.n += 1
        return dict(self.plans[(self.n - 1) % len(self.plans)], way=None)

    def learn(self, *a):
        pass

    def feel(self, economy):
        return 1.0

    def worth(self, illicit_share, illicit_thb):
        return 0.0

    def give_up(self):
        pass

    def profile(self):
        return {}


def blocked_at(papers, share):
    """Share of fraud refused when the score limit lets `share` of the eligible honest be suspected."""
    honest = sum(p[4] for p in papers)
    room = share * honest - sum(p[4] and p[1] and not p[2] for p in papers)
    scores = sorted((p[0] for p in papers if p[4] and not p[1]), reverse=True)
    limit = scores[max(0, int(room))] if int(room) < len(scores) else 0.0
    fraud = [p for p in papers if p[3]]
    return sum(p[1] or p[0] > limit for p in fraud) / max(1, len(fraud))


def sit(cfg, officer):
    """Exam results of the officer as it is now."""
    from .engine import Duel
    from .env import make_env
    cfg = copy.deepcopy(cfg)
    cfg.update(seed=SEED, exam_every=0, window_cases=10**9, audit_delay_cases=10**9)
    env = make_env(cfg["environment"], SEED, cfg["world"])
    supply = env.supply
    sim = getattr(env, "sim", None)

    def same_supply(case, docs, rng):
        """Papers handed in later must not shift the dice of the applicants that follow."""
        if sim is None or not docs:
            return supply(case, docs, rng)
        keep, sim._rng = sim._rng, random.Random(f"exam-{case.app['application_id']}-{docs}")
        try:
            return supply(case, docs, rng)
        finally:
            sim._rng = keep
    env.supply = same_supply
    d = Duel(cfg, env=env, customer=SameCustomer(env), officer=officer.without_names())
    papers, loans, judge = [], [], d.judge

    def noted(case, rng):
        out = judge(case, rng)
        rule, memo = out[3], out[4]
        # Refused whatever the score limit is: by a lending rule, or by one of the officer's own rules.
        anyway = bool(rule or memo.get("hit"))
        fraud = case.truth["is_fraud"]
        honest = not fraud and not {"CREDIT_OVERDUE", "DOC_MISSING"} & set(rule) and env.eligible(case)
        papers.append((memo.get("s", 0.0), anyway, bool(rule), fraud, honest))
        if hasattr(env, "repayment") and not rule and hasattr(d.officer, "default"):
            loans.append((getattr(d.officer, "full_risk", d.officer._risk), env.repayment(case)[0]["defaulted"]))
        return out
    d.judge = noted
    while d.cases < cfg["exam_cases"]:
        d.step()
    w = d.window
    extra = {}
    if loans:
        # Everyone who meets the ordinary rules, ranked by default risk alone, with a tenth of the good payers refused.
        good = sorted((r for r, bad in loans if not bad), reverse=True)
        limit = good[int(SAME_GOOD_REFUSED * len(good))]
        risky = [r for r, bad in loans if bad]
        extra = {"exam_bad_payers_found_rate": round(sum(r > limit for r in risky) / max(1, len(risky)), 4), "exam_bad_payers": len(risky)}
    return {**extra, "exam_fraud_blocked_rate": round(blocked_at(papers, SAME_STRICTNESS), 4),
            "exam_fraud_blocked_rate_own_limit": round(1 - w["fraud_approved"] / max(1, w["fraud"]), 4),
            "exam_false_alarm_rate_own_limit": round(w["false_alarm"] / max(1, w["honest_eligible"]), 4),
            "exam_illicit_thb_per_attempt": round(w["illicit_thb"] / max(1, w["attempts"])),
            "exam_fraud": w["fraud"], "exam_honest_eligible": w["honest_eligible"]}
