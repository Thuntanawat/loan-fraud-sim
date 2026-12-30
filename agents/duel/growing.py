"""Version 7 officer: grows the book. Three aims at once, set by the owner of the simulated company:
fewer honest customers taken for fraudsters, more good customers approved, fewer loans that go bad.

Being less strict alone would serve the first two at the cost of the third, so it works in other ways:
  smaller loan   a request over the ordinary limits (debt, value of the collateral) gets the largest loan that
                 fits, instead of a refusal, when nothing else speaks against the file. Someone who would
                 probably not manage the full loan is offered the largest one they probably can.
  second look    a file that looks suspicious but not hopeless gets the remaining checks before it is refused
  issuer check   asks the issuer whether an income document is genuine, in worlds that offer it
It also refuses doubtful payers more readily, as the smaller loans bring in enough good ones.
The limit for wrongly suspected customers is 6% instead of 10% (config "growth", all GUESSES).
"""
from . import trees
from .adaptive import AdaptiveOfficer
from .officer import clip

SIZE = {"LTV_OVER_LIMIT", "DSR_OVER_LIMIT", "RESIDUAL_INCOME_LOW", "AMOUNT_OVER_LIMIT"}     # a smaller loan cures these
LOOK = ("income_issuer_check", "second_appraisal", "field_visit")


class GrowingOfficer(AdaptiveOfficer):
    name = "officer_growing_v0.7"

    def __init__(self, cfg):
        super().__init__({**cfg, "sharper": {**cfg["sharper"], **{k: cfg["growth"][k] for k in ("first_checks", "max_false_alarm_rate", "max_extra_checks", "cost_good_payer_refused", "max_good_payers_refused")}}})
        self.growth = cfg["growth"]
        self.deal, self.kept_rule = None, []        # the loan on offer when it is not the one asked for; ordinary rules that stood
        self.quote = None       # set by the engine: (application, checks, amount) -> the same file with a smaller loan
        self._cut = None        # (share of the request on offer, the ordinary rules that stood in the way)

    # ---- a loan that fits
    def fit(self, app, vers, a):
        """Called after every round of checks. Returns the file with the largest loan the ordinary rules allow."""
        codes = {r["code"] for r in a["policy_failures"]}
        if self._first_look(vers) and not any(v["round"] > 1 for v in vers):
            self._cut, self.asked = None, app["loan"]["requested_amount"]
        if not codes or not codes <= SIZE or not self.growth["smaller_loans"] or not self.quote:
            return app, a
        least, low, high, best = self.growth["least_share"] * self.asked, 0.0, app["loan"]["requested_amount"], None
        got = self.quote(app, vers, least)
        if got[1]["policy_failures"]:
            return app, a
        low, best = least, got
        for _ in range(7):
            mid = (low + high) / 2
            got = self.quote(app, vers, mid)
            low, high, best = (low, mid, best) if got[1]["policy_failures"] else (mid, high, got)
        self._cut = (best[0]["loan"]["requested_amount"] / self.asked, (self._cut[1] if self._cut else []) + a["policy_failures"])
        return best

    def feats(self, app, vers, a):
        f = super().feats(app, vers, a)
        if self._cut:
            f["asked_too_much"] = clip((1 - self._cut[0]) * 2)
            for r in self._cut[1]:
                f["over:" + r["code"]] = 1.0
        return f

    def ability(self, app, a, f):
        """Most people who never pay are fraudsters, so the fraud score belongs in the default risk too."""
        g = super().ability(app, a, f)
        if self.growth["fraud_in_default"]:
            g["fraud_odds"] = clip(self.model.odds(f) + trees.total(self.model.forest, f)) / 2
        return g

    # ---- a second look before a refusal
    def choose_checks(self, app, vers, a, rng):
        picks = super().choose_checks(app, vers, a, rng)
        s, g = self.model.score(self._f), self.growth
        if g["second_look"] and self.threshold * g["look_from"] <= s <= g["look_to"]:
            done = {v["check_type"] for v in vers if v["result"] != "inconclusive"}
            picks += [k for k in LOOK if k in self.checks and k not in done and k not in picks]
        return picks

    def decide(self, app, vers, a):
        self.deal = None
        outcome, s, reasons, f = super().decide(app, vers, a)
        g, cut, self.kept_rule = self.growth, self._cut, []
        self.full_risk = self._risk
        if cut and not self._unable and (outcome != "approve" or s >= self.threshold * g["cut_below"]):
            # Over the ordinary limits and not a clean file: the ordinary refusal stands.
            self.kept_rule, self._refused = [r["code"] for r in cut[1]], True
            self.file[app["application_id"]]["refused"] = True
            return "reject", s, list(cut[1]) + reasons, f
        if self._unable and g["risk_offers"] and self.quote:
            room = g["least_share"] * self.asked
            for share in (.85, .7, .55, .4):
                amount = share * app["loan"]["requested_amount"]
                if amount < room:
                    break
                app2, a2 = self.quote(app, vers, amount)
                ability = self.ability(app2, a2, super().feats(app2, vers, a2))
                risk = self.default.score(ability)
                if not a2["policy_failures"] and risk < self.limit * g["cut_risk"]:
                    self._ability, self._risk = ability, risk
                    self._unable = self._refused = False
                    self.file[app["application_id"]]["refused"] = False
                    self.deal, outcome, reasons = app2["loan"], "approve", []
                    break
        if outcome == "approve" and cut and self.deal is None:
            self.deal = app["loan"]
        return outcome, s, reasons, f
