"""Version 3 officer: driven by a reward.

  +1    a fraud refused
  -0.5  an eligible honest applicant refused as a suspect
  -     a little for the price of the checks
Without the second line the best policy would be to refuse everybody.
The reward is paid when an audit reveals the truth, and it drives two things:
  which checks to make   policy gradient (REINFORCE) on top of the version 2 estimate
  how strict to be       the threshold that earned most on recent audits, inside the false-alarm limit
The risk score and the rules still learn as in version 2.
"""
import math

from .env import CHECKS
from .officer import clip
from .rules import RuleMakingOfficer, fires


class RewardedOfficer(RuleMakingOfficer):
    name = "officer_rewarded_v0.3"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.lean_to = {k: {} for k in CHECKS}      # learnt preference for each check, per situation
        self.expect = {}                            # reward expected in a situation
        self.earned = {"blocked": 0.0, "honest": 0.0, "checks": 0.0}    # points from audited cases
        self._steps = []

    def _meet(self, check):
        super()._meet(check)
        self.lean_to.setdefault(check, {})

    @staticmethod
    def _view(f, s, app):
        """The few things the choice of checks depends on."""
        x = {"one": 1.0, "risk": s * 2 - 1, "size": clip(f["requested_amount"]) / 2, "signs": min(3, sum(k.startswith("code:") for k in f)) / 3}
        x["asset:" + app["collateral"]["type"]] = 1.0
        return x

    def choose_checks(self, app, vers, a, rng):
        self._f = f = self.feats(app, vers, a)
        done = {v["check_type"]: v["result"] for v in vers}
        if self._first_look(vers):
            self._steps = []
        late = sum(v["check_type"] == "internal_duplicate_search" for v in vers) == 1
        open_ = [k for k in self.checks if k not in done or done[k] == "inconclusive"
                 or (k == "internal_duplicate_search" and late and done[k] == "pass")]
        left = self.cfg["max_extra_checks"] - self.extra(vers)
        if left <= 0 or not open_:
            return self._demanded(vers, f, [])
        x, e = self._view(f, self.model.score(f), app), self.cfg["explore"] / 2
        stake = app["loan"]["requested_amount"] * self.cfg["loss_share"]
        want = {}
        for k in open_:
            worth = self.find[k].score(f) * self.useful[k] * stake - self.costs[k]
            # Version 2 took a check whenever it was worth more than its price; here that is the starting opinion.
            z = 3 * math.tanh(worth / (.03 * stake + self.costs[k])) + sum(self.lean_to[k].get(i, 0.0) * v for i, v in x.items())
            p = e + (1 - 2 * e) / (1 + math.exp(-clip(z, -8, 8)))
            want[k] = (p, z + worth / stake * 5, rng.random() < p)
        picks = sorted((k for k in open_ if want[k][2]), key=lambda k: -want[k][1])[:left]
        # Checks that lost only for lack of room teach nothing about their own worth.
        self._steps.append((x, {k: round(want[k][0], 4) for k in open_ if k in picks or not want[k][2]}, picks))
        return self._demanded(vers, f, picks)

    def _first_look(self, vers):
        return self.extra(vers) == 0

    def _demanded(self, vers, f, picks):
        done = {v["check_type"] for v in vers}
        need = [k for r in self.live("active") if fires(r, f) for k in self.checks
                if k not in done and k not in picks and any(c[0] == "pass:" + k and c[1] == "<" for c in r["if"])]
        room = self.cfg["max_extra_checks"] + self.cfg["rule_extra_checks"] - self.extra(vers) - len(picks)
        return picks + list(dict.fromkeys(need))[:max(0, room)]

    def decide(self, app, vers, a):
        out = super().decide(app, vers, a)
        self._refused, self._spent = out[0] != "approve", sum(v["cost_thb"] for v in vers)
        self._used = self._steps if self.extra(vers) or len(self._steps) == 1 or not self._first_look(vers) else []
        self._steps = []
        return out

    def remember(self, f, s, rule_reject):
        # `rule_reject` also covers incomplete files, which are refused after decide().
        return dict(super().remember(f, s, rule_reject), steps=self._used, no=self._refused or rule_reject, spent=self._spent)

    def learn(self, memo, is_fraud, eligible, weight):
        super().learn(memo, is_fraud, eligible, weight)
        c = self.cfg
        won = c["reward_blocked"] * (is_fraud and memo["no"])
        lost = c["cost_honest_refused"] * (eligible and not is_fraud and memo["no"] and not memo["rule"])
        price = c["cost_per_1000_thb_checks"] * memo["spent"] / 1000
        for k, v in (("blocked", won), ("honest", -lost), ("checks", -price)):
            self.earned[k] += v * weight
        reward = won - lost - price
        for x, probs, picks in memo["steps"]:
            gain = reward - sum(self.expect.get(i, 0.0) * v for i, v in x.items())
            step = c["policy_rate"] * min(weight, 4) * clip(gain, -1, 1)
            for i, v in x.items():
                self.expect[i] = self.expect.get(i, 0.0) + .01 * min(weight, 4) * clip(gain, -1, 1) * v
                for k, p in probs.items():
                    old = self.lean_to[k].get(i, 0.0)
                    self.lean_to[k][i] = clip(old * .9999 + step * ((k in picks) - p) * v, -4, 4)

    def _retune(self):
        """The threshold that would have earned most on recent audits, among those inside the limit."""
        c = self.cfg
        honest = sum(w for _, fraud, ok, rule, hit, w in self.buf if ok and not fraud)
        if honest < 100:
            return
        used = sum(w for _, fraud, ok, rule, hit, w in self.buf if ok and not fraud and hit and not rule)
        allowed, points, best, th = honest * c["max_false_alarm_rate"] * c["limit_used"], 0.0, 0.0, 1.0
        for s, fraud, ok, rule, hit, w in sorted((r for r in self.buf if not r[3] and not r[4]), reverse=True):
            if ok and not fraud:
                used += w
                if used > allowed:
                    break
                points -= w * c["cost_honest_refused"]
            elif fraud:
                points += w * c["reward_blocked"]
            if points >= best:
                best, th = points, s
        self.threshold = min(.95, max(.05, .7 * self.threshold + .3 * th))

    def dump(self):
        return dict(super().dump(), lean_to=self.lean_to, expect=self.expect, earned=self.earned)

    def restore(self, s):
        super().restore(s)
        self.lean_to, self.expect, self.earned = {**self.lean_to, **s["lean_to"]}, s["expect"], s["earned"]
