"""Why the customer cheats: economic pressure on top of the reward.

pressure (0 to 1) comes from the economy that everybody lives in: living costs that rise faster than
household income, and recession. It changes three things, all GUESSES set in config "motive":
  how often  a larger share of applications is fraudulent
  who        ordinary people in need join the professional; they learn too, but keep to simple lies
             about their own income, debts and property, at most two at a time
  what for   money counts more, and a refusal deters less
Desperation grows on top of it with every refusal in a row: a family to feed and creditors at the door leave
no room to stop. A desperate customer never gives up, turns to schemes hardly tried before, and somebody who
had only lied about their own file starts to combine more lies and to take part in other people's schemes.
Two kinds of fraudster learn separately. The professional poses as a customer and does this for a living: when
its schemes stop paying it notices and turns to new ones, whatever the economy. The person in need is a real
customer under pressure, and may be recruited by a ring that lends vehicles to be pledged.
Honest applicants live under the same pressure, in the simulator, so pressure alone proves nothing.
With no pressure and "restless" 0 the customer is exactly the version 3 customer.
"""
from .inventor import InventiveCustomer

# What someone can do alone about their own file. No rings, partners or other people's names.
OWN_LIES = ("income_inflation", "occupation_fabrication", "document_forgery", "condition_misrepresentation",
            "debt_concealment", "loan_stacking", "staged_income", "strategic_default")


def pressure(economy, cfg):
    """0 = the starting economy or better, 1 = the hardest pressed."""
    if not economy:
        return 0.0
    squeeze = economy["cost_index"] / economy["income_index"] - 1     # costs up 10%, income up 4%: about 6%
    return min(1.0, max(0.0, squeeze / cfg["squeeze_full"]) * cfg["squeeze_weight"] + economy["recession"] * cfg["recession_weight"])


class PersonInNeed(InventiveCustomer):
    """Learns like the professional, from its own attempts only."""
    name = "customer_in_need_v0.6"
    recruited = 0.0         # chance that a ring comes along

    def propose(self, rng):
        plan = super().propose(rng)
        most = 2
        if rng.random() < self.desperate:       # past the point of caring: anything goes
            most = 4
        else:
            plan["manipulations"] = [m for m in plan["manipulations"] if m["type"] in OWN_LIES] or [
                {"type": rng.choice([t for t in self.types if t in OWN_LIES]), "intensity": round(rng.uniform(.1, 1), 2)}]
            if "vehicle_ring" in self.types and rng.random() < self.recruited:
                # The ring brings the vehicle; the customer only has to sign.
                plan["manipulations"] = plan["manipulations"][:1] + [{"type": "vehicle_ring", "intensity": round(rng.uniform(.1, 1), 2)}]
            plan["tactics"].pop("avoid_ring", None)
        if len(plan["manipulations"]) > most:
            keep = {m["type"] for m in rng.sample(plan["manipulations"], most)}
            plan["manipulations"] = [m for m in plan["manipulations"] if m["type"] in keep]
        return self._possible(plan, rng)


class MotivatedCustomer(InventiveCustomer):
    name = "customer_motivated_v0.6"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.need = PersonInNeed(cfg)
        self.motive = cfg["motive"]
        self.now = 0.0          # pressure at the moment
        self.refused = 0        # refusals in a row in the present campaign
        self.lately, self.usually = None, None      # share of the professional's attempts that win, short and long memory
        self.who = None         # who runs the present campaign: professional or in_need

    def bind(self, env):
        super().bind(env)
        self.need.bind(env)

    def catch_up(self, env):
        super().catch_up(env)
        self.need.catch_up(env)

    def feel(self, economy):
        """Called before every turn. Returns by how much fraud is more common than in normal times."""
        self.now = pressure(economy, self.motive)
        self.fail_cost = self.need.fail_cost = self.cfg["attempt_cost"] * (1 - self.motive["less_deterred"] * self.now)
        self.need.recruited = self.motive["recruited"] * self.now
        return 1 + self.motive["more_fraud"] * self.now

    def propose(self, rng):
        if self.who is None:
            share = self.motive["in_need_share"] * self.now
            self.who = "in_need" if share and rng.random() < share else "professional"
        # Nothing left to lose: from calm (0) to desperate (1) as refusals pile up, only under pressure.
        self.desperate = self.need.desperate = self.now * min(1.0, self.refused / self.motive["refusals_to_despair"])
        if self.who == "professional" and self.usually:
            # Its schemes are wearing out: time to invent.
            self.desperate = max(self.desperate, self.motive["restless"] * min(1.0, max(0.0, 1 - self.lately / self.usually) * 2))
        plan = self.need.propose(rng) if self.who == "in_need" else super().propose(rng)
        return dict(plan, who=self.who, refused=self.refused)

    def worth(self, illicit_share, illicit_thb):
        """The money part grows with the pressure."""
        pure = self.cfg["reward_approved"]
        return pure + (super().worth(illicit_share, illicit_thb) - pure) * (1 + self.motive["money_matters"] * self.now)

    def learn(self, plan, approved, gain, reasons):
        agent = self.need if plan["who"] == "in_need" else super()
        agent.learn(plan, approved, gain, reasons)
        if plan["who"] == "professional":
            self.lately = float(approved) if self.lately is None else self.lately + .03 * (approved - self.lately)
            self.usually = self.lately if self.usually is None else self.usually + .003 * (approved - self.usually)
        if plan["who"] == "in_need":
            self.points = self.need.points
        self.refused += 1
        if approved:
            self.give_up()

    def give_up(self):
        self.who, self.refused = None, 0

    def dump(self):
        return dict(super().dump(), need=self.need.dump(), who=self.who, refused=self.refused, lately=self.lately, usually=self.usually)

    def restore(self, s):
        self.need.restore(s["need"])
        super().restore({k: v for k, v in s.items() if k != "need"})
