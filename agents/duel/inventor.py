"""Version 2 customer: invents combinations instead of picking from a list.

Like version 1 it handles labels and strengths only; the simulator gives them meaning.
Five ways to come up with a plan compete, and the ones that pay are used more:
  policy    the version 1 learner (one learnt choice per fraud type and tactic)
  repeat    a plan that worked recently
  mutate    a working plan with one or two things changed
  cross     parts of two working plans put together
  invent    a combination hardly tried before
A plan that gets through earns extra the first times its combination is used, so
the customer keeps looking for ways the officer has not met.
"""
from .customer import LEVELS, LearningCustomer, softmax
from .env import COLLATERAL, FRAUD_TYPES, VEHICLES

WAYS = ["policy", "repeat", "mutate", "cross", "invent"]


def signature(plan):
    """The combination, ignoring strengths: what counts as a different way of cheating."""
    kinds = sorted(m["type"] for m in plan["manipulations"])
    return "+".join(kinds + sorted(f"{k}={v}" for k, v in plan.get("tactics", {}).items()))


class InventiveCustomer(LearningCustomer):
    name = "customer_inventive_v0.2"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.types, self.tactics = list(FRAUD_TYPES), {}
        self.tactic_logit = {}
        self.archive = {}       # signature -> {"plan", "value", "tries", "wins"}
        self.tries = {}         # signature -> times used, for the novelty prize
        self.way_value = dict.fromkeys(WAYS, .1)
        self.desperate = 0.0    # 0 to 1: how far this customer turns away from what it knows, see motive.py
        self.first_wins = 0     # combinations that got through for the first time

    def bind(self, env):
        """Takes over whatever fraud types and tactics the simulator offers."""
        self.types = [t for t in env.fraud_types if self.cfg["fraud_types"] == "all" or t in FRAUD_TYPES]
        self.tactics = {k: list(v) for k, v in env.tactics.items()} if self.cfg["fraud_types"] == "all" else {}
        for t in self.types:
            self.logit.setdefault(t, [1.8, 0.0, 0.0, 0.0, 0.0])
            self.usual.setdefault(t, .35)
        self.tactic_logit = {k: [1.0] + [0.0] * (len(v) - 1) for k, v in self.tactics.items()}   # option 0 = "do nothing special"

    def catch_up(self, env):
        """After taking over older knowledge: adds the fraud types and tactics it did not know."""
        old = self.tactic_logit
        self.bind(env)
        self.tactic_logit = {k: old[k] if len(old.get(k, ())) == len(v) else v for k, v in self.tactic_logit.items()}

    # ---- coming up with a plan
    def propose(self, rng):
        have = [a for a in self.archive.values() if a["wins"]]
        ways = WAYS if len(have) >= 5 else ["policy", "invent"]
        p = softmax([self.way_value[w] * 6 for w in ways])
        way = rng.choices(ways, [.6 * q + .4 / len(ways) for q in p])[0]
        if self.desperate and rng.random() < self.desperate * .5:
            way = rng.choice([w for w in ways if w in ("mutate", "cross", "invent")])
        plan = getattr(self, "_" + way)(rng, have)
        plan["way"] = way
        return self._possible(plan, rng)

    @staticmethod
    def _possible(plan, rng):
        """A ring that lends vehicles has no land to lend."""
        if plan["collateral_type"] not in VEHICLES and any(m["type"] == "vehicle_ring" for m in plan["manipulations"]):
            plan["collateral_type"] = rng.choice(VEHICLES)
        return plan

    def _pick(self, rng, have):
        """Better plans more often; a little luck keeps second-best ones alive."""
        few = rng.sample(have, min(6, len(have)))
        return max(few, key=lambda a: a["value"] + rng.random() * .1)["plan"]

    def _make(self, used, tactics, ctype):
        return {"collateral_type": ctype, "manipulations": [{"type": t, "intensity": round(used[t], 2)} for t in self.types if used.get(t)],
                "tactics": {k: v for k, v in tactics.items() if v != self.tactics[k][0]}}

    def _policy(self, rng, have):
        while True:
            used = {t: LEVELS[rng.choices(range(len(LEVELS)), self._probs(t))[0]] for t in self.types}
            if any(used.values()):
                break
        e = self.cfg["explore"]
        tactics = {k: rng.choices(v, [(1 - e) * p + e / len(v) for p in softmax(self.tactic_logit[k])])[0] for k, v in self.tactics.items()}
        ctype = rng.choices(COLLATERAL, [(1 - e) * p + e / len(COLLATERAL) for p in softmax(self.asset)])[0]
        return self._make(used, tactics, ctype)

    @staticmethod
    def _open_up(plan):
        return {m["type"]: m["intensity"] for m in plan["manipulations"]}, dict(plan.get("tactics", {})), plan["collateral_type"]

    def _repeat(self, rng, have):
        return self._make(*self._open_up(self._pick(rng, have)))

    def _mutate(self, rng, have):
        used, tactics, ctype = self._open_up(self._pick(rng, have))
        for _ in range(rng.choice([1, 1, 2, 3])):
            what = rng.random()
            if what < .35 and used:             # stronger or weaker
                t = rng.choice(sorted(used))
                used[t] = min(1, max(.05, used[t] + rng.gauss(0, .2)))
            elif what < .6:                     # add something
                used[rng.choice(self.types)] = round(rng.uniform(.1, 1), 2)
            elif what < .75 and len(used) > 1:  # drop what refusals point at, otherwise anything
                blame = {t: sum(max(0, self.link.get(f"{r}|{t}", 0)) * n for r, n in self.hurt.items()) + .01 for t in sorted(used)}
                used.pop(rng.choices(list(blame), list(blame.values()))[0])
            elif what < .9 and self.tactics:
                k = rng.choice(sorted(self.tactics))
                tactics[k] = rng.choice(self.tactics[k])
            else:
                ctype = rng.choice(COLLATERAL)
        return self._make(used, tactics, ctype)

    def _cross(self, rng, have):
        a, b = self._open_up(self._pick(rng, have)), self._open_up(self._pick(rng, have))
        both = {t: a[0].get(t) or b[0].get(t) for t in self.types if t in a[0] or t in b[0]}
        used = {t: v for t, v in both.items() if (t in a[0] and t in b[0]) or rng.random() < .6}
        if not used:
            used = dict(a[0])
        return self._make(used, {**a[1], **{k: v for k, v in b[1].items() if rng.random() < .5}}, rng.choice([a[2], b[2]]))

    def _invent(self, rng, have):
        best = None
        for _ in range(6):
            kinds = rng.sample(self.types, rng.choice([1, 2, 2, 3, 3, 4]))
            tactics = {k: rng.choice(v) if rng.random() < .5 else v[0] for k, v in self.tactics.items()}
            plan = self._make({t: round(rng.uniform(.1, 1), 2) for t in kinds}, tactics, rng.choice(COLLATERAL))
            n = self.tries.get(signature(plan), 0)
            if best is None or n < best[0]:
                best = (n, plan)
        return best[1]

    # ---- learning
    def learn(self, plan, approved, gain, reasons):
        sig, way = signature(plan), plan["way"]
        n = self.tries.get(sig, 0)
        self.tries[sig] = n + 1
        fresh = self.cfg["novelty_prize"] / (1 + n) ** .5 * (1 + self.desperate) if approved else 0
        reward = (gain + fresh if approved else -self.fail_cost) / self.scale
        self.way_value[way] += .02 * (reward - self.way_value[way])
        cell = self.archive.setdefault(sig, {"plan": None, "value": reward, "tries": 0, "wins": 0})
        self.first_wins += approved and not cell["wins"]
        cell["tries"] += 1
        cell["wins"] += approved
        cell["value"] += max(.15, 1 / cell["tries"]) * ((gain if approved else -self.fail_cost) / self.scale - cell["value"])
        if approved or cell["plan"] is None:
            cell["plan"] = {k: plan[k] for k in ("collateral_type", "manipulations", "tactics")}
        if len(self.archive) > self.cfg["archive"]:
            for k in sorted(self.archive, key=lambda k: self.archive[k]["value"])[:self.cfg["archive"] // 5]:
                del self.archive[k]
        if len(self.tries) > 20000:
            self.tries = {k: v for k, v in self.tries.items() if v > 1}
        for k, v in self.tactics.items():
            self._step(self.tactic_logit[k], v.index(plan["tactics"].get(k, v[0])), reward - self.base, self.cfg["learning_rate"], self.cfg["entropy"])
        super().learn(plan, approved, gain + fresh, reasons)

    def dump(self):
        out = super().dump()
        out.update({k: getattr(self, k) for k in ("tactic_logit", "archive", "tries", "way_value", "first_wins")})
        return out
