"""Fraudulent customer agent.

It only picks labels and strengths ("income_inflation at 0.5"); the simulator
turns them into numbers. Nothing here describes how to forge anything.
Learning: policy gradient (REINFORCE) over one choice per fraud type, plus a
short memory of which choices each refusal reason tends to follow.
"""
import math

from .env import COLLATERAL, FRAUD_TYPES

LEVELS = [0.0, 0.25, 0.5, 0.75, 1.0]


def softmax(x):
    m = max(x)
    e = [math.exp(v - m) for v in x]
    t = sum(e)
    return [v / t for v in e]


def strategy_id(plan):
    parts = [f"{m['type']}@{m['intensity']}" for m in plan["manipulations"]]
    parts += [f"{k}={v}" for k, v in plan.get("tactics", {}).items()]
    return plan["collateral_type"] + "|" + "+".join(sorted(parts))


class LearningCustomer:
    name = "customer_policy_gradient_v0.1"

    def __init__(self, cfg):
        self.cfg = cfg
        # Start with roughly two or three manipulations per application.
        self.types = list(FRAUD_TYPES)
        self.logit = {t: [1.8, 0.0, 0.0, 0.0, 0.0] for t in FRAUD_TYPES}
        self.asset = [0.0] * len(COLLATERAL)
        self.base = 0.0
        self.link = {}      # "reason|type" -> how much more often than usual the type was in use
        self.usual = {t: .35 for t in FRAUD_TYPES}
        self.hurt = {}      # reasons met in the current campaign
        self.frozen = False
        self.scale = cfg["reward_approved"] + cfg["reward_illicit"] + cfg["reward_size"]
        self.points = 0.0   # reward of the last attempt
        self.fail_cost = cfg["attempt_cost"]

    def bind(self, env):
        """Version 1 knows only the original fraud types and no tactics."""

    def catch_up(self, env):
        self.bind(env)

    def _probs(self, t):
        x = list(self.logit[t])
        push = sum(max(0, self.link.get(f"{r}|{t}", 0)) * n for r, n in self.hurt.items())
        x[0] += self.cfg["adapt_strength"] * min(3, push)
        e = self.cfg["explore"]
        return [(1 - e) * p + e / len(x) for p in softmax(x)]

    def propose(self, rng):
        while True:
            pick = {t: rng.choices(range(len(LEVELS)), self._probs(t))[0] for t in FRAUD_TYPES}
            if any(pick.values()):      # at least one lie, otherwise it is not a fraud attempt
                break
        e = self.cfg["explore"]
        pa = [(1 - e) * p + e / len(COLLATERAL) for p in softmax(self.asset)]
        ctype = rng.choices(COLLATERAL, pa)[0]
        return {"collateral_type": ctype,
                "manipulations": [{"type": t, "intensity": LEVELS[i]} for t, i in pick.items() if i]}

    def learn(self, plan, approved, gain, reasons):
        """The customer only learns what a real one would: the answer, the stated reasons, its own gain."""
        used = {m["type"]: m["intensity"] for m in plan["manipulations"]}
        if approved:
            self.hurt = {}
        else:
            for r in {x["code"] for x in reasons}:
                self.hurt[r] = min(3, self.hurt.get(r, 0) + 1)
                if not self.frozen:
                    for t in self.types:
                        k = f"{r}|{t}"
                        d = (t in used) - self.usual[t]
                        self.link[k] = self.link.get(k, 0) * .97 + .03 * d * 3
            self.hurt = {k: v * .8 for k, v in self.hurt.items() if v > .1}
        if self.frozen:
            return
        self.points = gain if approved else -self.fail_cost
        reward = self.points / self.scale
        adv = reward - self.base
        self.base += .01 * adv
        lr, ent = self.cfg["learning_rate"], self.cfg["entropy"]
        for t in self.types:
            self.usual[t] += .005 * ((t in used) - self.usual[t])
            self._step(self.logit[t], min(range(len(LEVELS)), key=lambda i: abs(LEVELS[i] - used[t]) if i else 9) if t in used else 0, adv, lr, ent)
        self._step(self.asset, COLLATERAL.index(plan["collateral_type"]), adv, lr, ent)

    @staticmethod
    def _step(x, chosen, adv, lr, ent):
        p = softmax(x)
        h = -sum(q * math.log(q + 1e-12) for q in p)
        for i, q in enumerate(p):
            x[i] += lr * (adv * ((i == chosen) - q) - ent * q * (math.log(q + 1e-12) + h))

    def feel(self, economy):
        """How much commoner fraud is than in normal times. This customer has no motive but the reward."""
        return 1.0

    def worth(self, illicit_share, illicit_thb):
        """Points of an approved fraud: for getting through, for the share that is illicit, and for its size."""
        c = self.cfg
        size = min(1.0, math.log1p(illicit_thb / 20000) / math.log1p(c["size_full_thb"] / 20000))
        return c["reward_approved"] + c["reward_illicit"] * illicit_share + c["reward_size"] * size

    def give_up(self):
        """The campaign ended without a win."""

    def profile(self):
        """Chance that each fraud type is used at all; for charts."""
        return {t: round(1 - softmax(self.logit[t])[0], 4) for t in self.types}

    def dump(self):
        return {k: getattr(self, k) for k in ("logit", "asset", "base", "link", "usual", "hurt")}

    def restore(self, s):
        for k, v in s.items():
            setattr(self, k, v)


class RandomCustomer(LearningCustomer):
    """Comparison customer that never learns."""
    name = "customer_random_v0.1"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.frozen = True

    def learn(self, plan, approved, gain, reasons):
        pass
