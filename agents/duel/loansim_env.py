"""Connects the duel to the full simulation in loan-sim/simulation."""
import os
import random
import sys

from .env import Case

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "simulation")))
from loansim import LoanSim, assess, describe_falsification, load_config  # noqa: E402
from loansim.codes import MESSAGES, fraud_types  # noqa: E402
from loansim import falsification, loan_terms  # noqa: E402,F401
from loansim.finance import installment  # noqa: E402
from loansim.runner import eligible_on_truth  # noqa: E402

REMEMBER = 1000     # applications the simulated company keeps on file; keeps checkpoints small

# An honest customer may come back while an earlier application is still open. The simulator writes that
# later application only afterwards, so a repeated duplicate search would find later applications for fraud
# alone, a giveaway. This adds the missing ones: share of honest applicants with a later application in sight
# at round 2 and 3, on the same collateral or on another. Measured in 3 runs of 30,000 cases.
COMES_BACK = {2: (.0007, .0022), 3: (.0040, .0135)}

TACTICS = {     # first option = nothing special
    "ask_level": [None, 0.3, 0.6, 0.9], "pledge_gap_hours": [None, 12, 36, 72],
    "channel": [None, "branch", "online"], "avoid_ring": [False, True],
}


class LoansimEnv:

    messages = MESSAGES

    def __init__(self, seed, world="v2_1"):
        cfg = load_config(profile=None if world == "v1" else world)
        self.name = "loansim" if world == "v1" else "loansim-" + world
        self.fraud_types = list(fraud_types(cfg))
        self.tactics = {} if world == "v1" else TACTICS
        cfg["world"]["retention"] = min(cfg["world"]["retention"], REMEMBER)
        self.cfg, self.sim = cfg, LoanSim(cfg, seed)
        self.costs = {k: v["cost"] for k, v in cfg["checks"].items()}
        self.mandatory, self.max_rounds = cfg["process"]["mandatory_checks"], cfg["process"]["max_rounds"]

        if "economy" in cfg:        # worlds from v3 on
            self.economy = self.sim.economy
            self.repayment = self._repayment
        self.offers = "income_issuer_check" in cfg["checks"]        # worlds from v6 on: other terms may be offered
        if self.offers:
            self.accepts = self._accepts

    def _repayment(self, case, loan=None):
        """What becomes of the loan if it is approved: (what the lender will see month by month, what stays hidden).
        `loan` = other terms than those asked for; income, setbacks and intent stay the same."""
        return self.sim.repay(case.app["application_id"], loan) if loan else self.sim.repay(case.app["application_id"])

    def _accepts(self, case, loan):
        return self.sim.respond_to_offer(case.app["application_id"], loan) == "accept"

    def quote(self, app, vers, amount):
        """The officer's own arithmetic: the same file with a loan of `amount`, same rate and term, checked again."""
        app = {**app, "loan": loan_terms(app, max(1000, int(amount // 1000 * 1000)))}
        return app, self.assess(app, vers)

    # The simulation keeps its own seeded generator, saved by dump(); `rng` is not needed here.
    def honest(self, rng):
        return [Case(*self.sim.honest_application())]

    def fraud(self, plan, strategy_id, rng):
        apps, truths = self.sim.fraud_applications(plan["manipulations"], source="agent:customer", strategy_id=strategy_id,
                                                   collateral_type=plan.get("collateral_type"),
                                                   tactics=plan.get("tactics") or None)
        return [Case(a, t) for a, t in sorted(zip(apps, truths), key=lambda x: x[0]["submitted_at"])]

    def check(self, case, kind, rnd, rng):
        v = self.sim.verify(case.app["application_id"], kind, rnd)
        if kind == "internal_duplicate_search" and rnd in COMES_BACK and self.tactics and not case.truth["is_fraud"]:
            own = random.Random(f"comes-back-{self.sim.seed}-{case.app['application_id']}")
            u, later = own.random(), f"APP-{own.getrandbits(48):012x}"
            same, either = COMES_BACK[rnd]
            if u < either:
                v["result"] = "fail"
                v["findings"]["matches"].insert(0, later)
                v["findings"]["matched_on"][later] = ["collateral"] * (u < same) + ["person", "contact"]
        return v

    def supply(self, case, doc_types, rng):
        return self.sim.supply_documents(case.app["application_id"], doc_types) if doc_types else []

    def assess(self, app, vers):
        return assess(app, vers, self.cfg)

    # ---- scoring only, uses the truth
    def falsified(self, app, truth, vers):
        """What was false in a fraudulent application and why it was or was not noticed. `app` as the officer last saw it."""
        return describe_falsification(app, truth, vers, self.cfg)

    def eligible(self, case):
        return eligible_on_truth(case.app, case.truth, self.cfg)

    def entitled_amount(self, case):
        """What the lender would have lent had it known the truth."""
        t, loan, p = case.truth, case.app["loan"], self.cfg["policy"]
        kinds = set(t["fraud_types"])
        if not t["true_owner"] or t["true_lien"] or kinds & {"identity_misuse", "nominee_borrower"}:
            return 0
        income, cap = t["true_monthly_income"], p["dsr_max"]
        if income < p["income_min"]:
            return 0
        room = min(income * cap["below_split" if income < cap["income_split"] else "above_split"], income - p["residual_income_min"])
        afford = max(0, room - t["true_monthly_debt"]) / installment(1_000_000, loan["annual_rate"], loan["term_months"]) * 1_000_000
        amount = min(afford, t["true_collateral_value"] * p["ltv_max"][case.app["collateral"]["type"]], loan["requested_amount"])
        return 0 if kinds & {"double_pledge", "loan_stacking"} and not self._first(case) else amount

    def _first(self, case):
        """Of several loans in one scheme, one is what an honest borrower could have had."""
        same = [r["app"] for r in self.sim._records.values() if r["truth"]["case_id"] == case.truth["case_id"]]
        return not same or same[0]["application_id"] == case.app["application_id"]

    # The saved state holds the hidden truth: it belongs in the run's own checkpoint only.
    def dump(self):
        return self.sim.export_state()

    def restore(self, state):
        self.sim.import_state(state)
