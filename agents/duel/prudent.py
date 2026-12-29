"""Version 5 officer: also keeps out borrowers who are unlikely to repay.

That covers people who never meant to pay and honest people who cannot afford the loan. Neither shows at
once, so there is a second model, for default, beside the fraud score:
  learns   only from approved loans, months later, when payments have been missed or the loan has held
  refuses  where the expected loss outweighs the expected profit, while good payers it turns
           away stay under their own limit
  probes   now and then approves a loan it would refuse for this reason alone. A refused loan never
           shows whether it would have been repaid, so without probes a mistake could last forever.
"""
import math
import random
from collections import deque

from .officer import clip
from .preventive import PreventiveOfficer, TreeModel

CODE = "REPAYMENT_RISK"


class PrudentOfficer(PreventiveOfficer):
    name = "officer_prudent_v0.5"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.default = TreeModel(cfg["learning_rate"], cfg["l2"], dict(cfg, trees_every=cfg["trees_every_loans"]))
        self.limit = 1.0        # default risk above which a loan is refused; 1 = nobody yet
        self.lately = deque(maxlen=1000)            # default risk of the latest applicants with nothing else against them
        self.decided = 0
        self.finished = 0

    def feats(self, app, vers, a):
        """Adds the signs of a strained household. Honest people show them too, so they weigh only what audits teach."""
        f, p = super().feats(app, vers, a), app["applicant"]
        for v in vers:
            if "recent_inquiries" in v["findings"]:
                f["recent_inquiries"] = clip(v["findings"]["recent_inquiries"] * .5)
        if p.get("months_at_address") is not None:
            f["new_address"] = clip(1.5 - math.log1p(p["months_at_address"]) / 3)
        if a["metrics"].get("cash_surplus_ratio") is not None:
            f["cash_surplus"] = clip(a["metrics"]["cash_surplus_ratio"] * 3)
        return f

    def ability(self, app, a, f):
        """What decides whether somebody can keep paying, added to everything the fraud score uses."""
        m, loan, g = a["metrics"], app["loan"], {k: v for k, v in f.items() if not k.startswith("rule:")}
        income = max(1, m["verified_monthly_income"])
        left = (income - m["total_monthly_debt"]) / 10000
        g["money_left"] = clip(left)
        g["term"] = clip(loan["term_months"] / 36)
        g["instalment_share"] = clip(loan["monthly_installment"] / income * 4)
        now = app.get("economy")        # public knowledge on the day of the application
        if now:
            squeeze = clip((now["cost_index"] / now["income_index"] - 1) * 5)
            g["costs_ahead_of_income"], g["recession"] = squeeze, clip(now["recession"])
            g["dsr_in_hard_times"] = clip(f["dsr"] * (max(0, squeeze) + now["recession"]))
            if "cash_surplus_ratio" in m:
                g["surplus_in_hard_times"] = f["cash_surplus"] * now["recession"]
        return g

    def decide(self, app, vers, a):
        outcome, s, reasons, f = super().decide(app, vers, a)
        self._ability = self.ability(app, a, f)
        self._risk, self._probe, self._unable = self.default.score(self._ability), False, False
        if outcome == "approve" and self.finished >= self.cfg["loans_before_refusing"]:
            self.lately.append(round(self._risk, 5))
            self.decided += 1
            if self.decided % 100 == 0:
                self._set_limit()
        if outcome == "approve" and self._risk >= self.limit:
            # The dice come from the application itself, so that a replay is exact.
            self._probe = random.Random("probe-" + app["application_id"]).random() < self.cfg["probe_rate"]
            if not self._probe:
                self._unable, self._refused = True, True
                self.file[app["application_id"]]["refused"] = True
                outcome = "reject"
                reasons = [{"code": CODE, "effect": "reject", "message_th": "ความเสี่ยงผ่อนไม่ไหวหรือไม่จ่ายสูงเกินเกณฑ์", "metric": "default_risk",
                            "value": round(self._risk, 4), "threshold": round(self.limit, 4), "config_key": "officer.learned_default_limit"}]
        return outcome, s, reasons, f

    def remember(self, f, s, rule_reject):
        # Refused for repayment is no accusation of fraud: it takes no room under the false-alarm limit.
        return super().remember(f, s, rule_reject or self._unable)

    def remember_loan(self):
        """Kept with an approved loan until its result is known."""
        return {"f": {k: round(v, 4) for k, v in self._ability.items()}, "probe": self._probe}

    def learn_loan(self, memo, defaulted):
        weight = min(5.0, 1 / self.cfg["probe_rate"]) if memo["probe"] else 1.0     # a probe speaks for those refused
        self.default.update(memo["f"], float(defaulted), weight)
        self.finished += 1

    def _set_limit(self):
        """Refuse where the expected loss is above the expected profit, riskiest first, until the good payers
        among them reach their limit. Uses the scores of recent applicants under today's model, not those of
        loans from months ago: the economy and the customers have moved on since."""
        c = self.cfg
        worth_it = c["cost_good_payer_refused"] / (c["cost_good_payer_refused"] + c["reward_default_avoided"])
        room, limit = sum(1 - r for r in self.lately) * c["max_good_payers_refused"], 1.0
        for r in sorted(self.lately, reverse=True):
            room -= 1 - r
            if r < worth_it or room < 0:
                break
            limit = r
        self.limit = limit

    def dump(self):
        return dict(super().dump(), default=self.default.dump(), limit=self.limit, lately=list(self.lately), decided=self.decided, finished=self.finished)

    def restore(self, s):
        super().restore(s)
        self.default.restore(s["default"])
        self.limit, self.finished, self.decided = s["limit"], s["finished"], s["decided"]
        self.lately = deque(s["lately"], maxlen=1000)
