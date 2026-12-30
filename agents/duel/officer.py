"""Loan officer agent. Sees only the officer view: applications and check results.

Learns from cases whose truth is revealed later by audit (`learn`), never at
decision time. Replaceable: anything with the same methods can take its place.
"""
import copy
import math
from collections import deque

from .env import CHECKS


def clip(x, lo=-3.0, hi=3.0):
    return lo if x < lo else hi if x > hi else x


def features(app, vers, a):
    """Numbers the officer reasons with. Uses the application, check results and `assess` output only."""
    p, c, docs, mt = app["applicant"], app["collateral"], app["documents"], a["metrics"]
    ap = c["appraisal"]
    income = max(p["declared_monthly_income"], 1)
    tamper = [d["scan"]["tamper_score"] for d in docs] or [0]
    doc_inc = [d["fields"]["monthly_income"] for d in docs if "monthly_income" in d["fields"]]
    f = {
        "bias": 1.0,
        "tamper_max": max(tamper) * 2,
        "tamper_mean": sum(tamper) / len(tamper) * 4,
        "low_legibility": 1 - min([d["scan"]["legibility"] for d in docs] or [1]),
        "appraisal_over_reference": clip((ap["appraised_value"] / max(ap["reference_value"], 1) - 1) * 4),
        "doc_income_gap": clip((1 - min(doc_inc) / income) * 3) if doc_inc else 0.0,
        "debt_share": clip(p["declared_monthly_debt"] / income * 3),
        "no_debt_declared": float(p["declared_monthly_debt"] < .01 * income),
        "short_employment": float(p["months_in_job"] < 12),
        "owner_mismatch": float(c["declared_owner_national_id"] != p["national_id"]),
        "ltv": clip(mt["ltv"] * 2), "dsr": clip(mt["dsr"] * 2),
        "requested_amount": clip(math.log(max(app["loan"]["requested_amount"], 1) / 200000)),
        "job:" + p["occupation"]: 1.0,
        "asset:" + c["type"]: 1.0,
        "income_for_job:" + p["occupation"]: clip(math.log(income / 20000)),
    }
    for r in a["signals"] + a["adverse"] + a["policy_failures"]:
        f["code:" + r["code"]] = 1.0
    for v in vers:      # a later result of the same check replaces the earlier one
        k, x = v["check_type"], v["findings"]
        for old in ("pass:", "fail:", "inconclusive:"):
            f.pop(old + k, None)
        f[f"{v['result']}:{k}"] = 1.0
        if "monthly_debt" in x:
            f["hidden_debt"] = clip((x["monthly_debt"] - p["declared_monthly_debt"]) / income * 8)
        if "estimated_monthly_income" in x:
            f["income_gap"] = clip((1 - x["estimated_monthly_income"] / income) * 3)
        if "appraised_value" in x:
            f["value_gap"] = clip((1 - x["appraised_value"] / max(ap["appraised_value"], 1)) * 4)
    return f


class Logistic:
    """Online logistic regression with per-weight step sizes."""

    def __init__(self, lr, l2):
        self.lr, self.l2, self.w, self.g = lr, l2, {}, {}

    def score(self, f):
        w = self.w
        z = sum(w.get(k, 0.0) * v for k, v in f.items())
        return 1 / (1 + math.exp(-clip(z, -30, 30)))

    def update(self, f, y, weight=1.0):
        self.step(f, (self.score(f) - y) * weight)

    def step(self, f, err):
        for k, v in f.items():
            grad = err * v + self.l2 * self.w.get(k, 0.0)
            self.g[k] = self.g.get(k, 1e-2) * .9998 + grad * grad
            self.w[k] = self.w.get(k, 0.0) - self.lr * grad / math.sqrt(self.g[k])

    def top(self, f, n=4):
        parts = [(k, round(self.w.get(k, 0.0) * v, 3)) for k, v in f.items() if k != "bias"]
        return sorted(parts, key=lambda t: -t[1])[:n]

    def dump(self):
        return {"w": self.w, "g": self.g}

    def restore(self, s):
        self.w, self.g = dict(s["w"]), dict(s["g"])


class LearningOfficer:
    name = "officer_online_logistic_v0.1"
    first_checks = []       # made on every case, on top of the mandatory ones

    def __init__(self, cfg):
        self.cfg = cfg
        lr, l2 = cfg["learning_rate"], cfg["l2"]
        self.model = Logistic(lr, l2)
        self.find = {k: Logistic(lr, l2) for k in CHECKS}   # chance that a check finds a problem
        self.useful = {k: 0.5 for k in CHECKS}              # share of those problems that were real fraud
        self.threshold = 0.5
        self.buf = deque(maxlen=cfg["buffer"])
        self.seen = 0
        self.costs = dict.fromkeys(CHECKS, 0)               # filled in from the simulated lender
        self.checks = list(CHECKS)

    def offer(self, checks):
        """Checks this lender offers on top of the usual ones: the officer has to learn what they are worth."""
        for k in checks:
            if k not in self.checks:
                self.checks.append(k)
                self._meet(k)

    def _meet(self, check):
        self.find.setdefault(check, Logistic(self.cfg["learning_rate"], self.cfg["l2"]))
        self.useful.setdefault(check, 0.5)

    def feats(self, app, vers, a):
        return features(app, vers, a)

    def choose_checks(self, app, vers, a, rng):
        """Extra checks worth their price, or none. Called again when the results are in."""
        self._f = f = self.feats(app, vers, a)
        done = {v["check_type"]: v["result"] for v in vers}
        # Other branches' applications show up a day later, so a repeated search can find more.
        late = sum(v["check_type"] == "internal_duplicate_search" for v in vers) == 1
        open_ = [k for k in self.checks if k not in done or done[k] == "inconclusive"
                 or (k == "internal_duplicate_search" and late and done[k] == "pass")]
        left = self.cfg["max_extra_checks"] - self.extra(vers)
        if left <= 0 or not open_:
            return []
        if rng.random() < self.cfg["explore"]:
            return rng.sample(open_, min(left, len(open_)))
        # Expected loss avoided by each check, minus its price, in THB.
        stake = app["loan"]["requested_amount"] * self.cfg["loss_share"]
        value = {k: self.find[k].score(f) * self.useful[k] * stake - self.costs[k] for k in open_}
        picks = [k for k in sorted(open_, key=lambda k: -value[k])[:left] if value[k] > 0]
        return picks if sum(value[k] for k in picks) > self.cfg["extra_round_cost"] else []

    @staticmethod
    def extra(vers):
        return sum(v["round"] > 1 for v in vers)

    def saw(self, results):
        """Learns which checks find problems. Needs no hidden truth."""
        for v in results:
            if v["result"] != "inconclusive":
                self.find[v["check_type"]].update(self._f, float(v["result"] == "fail"))

    def decide(self, app, vers, a):
        """Returns (outcome, score, reasons, features)."""
        f = self.feats(app, vers, a)
        s = self.model.score(f)
        reasons = list(a["policy_failures"])
        if s >= self.threshold:
            reasons += [dict(r, effect="reject") for r in a["adverse"] + a["signals"]]
            reasons.append({"code": "FRAUD_SCORE_HIGH", "effect": "reject", "message_th": "คะแนนเสี่ยงทุจริตสูงเกินเกณฑ์",
                            "metric": "fraud_score", "value": round(s, 4), "threshold": round(self.threshold, 4),
                            "config_key": "officer.learned_threshold"})
        return ("reject" if reasons else "approve"), s, reasons, f

    def explain(self, f):
        return [{"feature": k, "contribution": v} for k, v in self.model.top(f) if v > 0]

    def remember(self, f, s, rule_reject):
        return {"f": {k: round(v, 4) for k, v in f.items()}, "s": s, "rule": rule_reject}

    def learn(self, memo, is_fraud, eligible, weight):
        """memo is what `remember` returned at decision time; the truth arrives later, by audit."""
        f, y = memo["f"], float(is_fraud)
        self.model.update(f, y, weight)
        for k in self.checks:
            if "fail:" + k in f:
                self.useful[k] += min(1, .02 * weight) * (y - self.useful[k])
        self.buf.append((round(memo["s"], 5), bool(is_fraud), bool(eligible), bool(memo["rule"]), bool(memo.get("hit")), weight))
        self.seen += 1
        if self.seen % self.cfg["threshold_every"] == 0:
            self._retune()

    def _retune(self):
        """Lowest threshold that keeps honest applicants taken for fraudsters under the limit.

        Those whom an ordinary lending rule refuses anyway are not false alarms and take up no room."""
        good = sorted(((1.0 if hit else s, w) for s, fraud, ok, rule, hit, w in self.buf if ok and not fraud and not rule), reverse=True)
        total = sum(w for s, fraud, ok, rule, hit, w in self.buf if ok and not fraud)
        if total < 100:
            return
        # Extra margin, because scores of past cases came from older weights.
        allowed, used, th = total * self.cfg["max_false_alarm_rate"] * .8, 0.0, 1.0
        for s, w in good:
            used += w
            if used > allowed:
                break
            th = s
        self.threshold = min(.95, max(.05, .7 * self.threshold + .3 * th))

    def without_names(self):
        """A copy that keeps its skill but forgets whom it has met: it sits the exam."""
        return copy.deepcopy(self)

    def dump(self):
        return {"model": self.model.dump(), "find": {k: m.dump() for k, m in self.find.items()},
                "useful": self.useful, "threshold": self.threshold, "buf": list(self.buf), "seen": self.seen}

    def restore(self, s):
        self.model.restore(s["model"])
        for k, m in self.find.items():
            if k in s["find"]:
                m.restore(s["find"][k])
        self.useful, self.threshold, self.seen = {**self.useful, **s["useful"]}, s["threshold"], s["seen"]
        self.buf = deque((tuple(x) for x in s["buf"]), maxlen=self.cfg["buffer"])


class RuleOfficer:
    """Fixed comparison officer that never learns.

    Same rules as BaselineOfficer in loan-sim/simulation: follow up each warning sign, refuse on any bad finding."""
    name = "officer_fixed_rules_v0.1"
    first_checks = []
    threshold = None
    FOLLOW_UP = {
        "DOC_TAMPER_SUSPECTED": ("identity_check", "income_crosscheck", "employer_callback"),
        "INCOME_DOC_MISMATCH": ("income_crosscheck",), "OWNER_DOC_MISMATCH": ("registry_lookup", "field_visit"),
        "APPRAISAL_GAP": ("second_appraisal",), "DEBT_UNDISCLOSED": ("income_crosscheck",),
        "DUPLICATE_PERSON": ("identity_check", "internal_duplicate_search"), "SHARED_CONTACT": ("identity_check", "field_visit"),
    }

    def __init__(self, cfg=None):
        self.costs = {}

    def offer(self, checks):
        pass

    def _open(self, vers, a):
        done = {v["check_type"]: v["result"] for v in vers}
        want = [c for s in a["signals"] for c in self.FOLLOW_UP.get(s["code"], ())]
        return [c for c in dict.fromkeys(want + list(done)) if done.get(c, "inconclusive") == "inconclusive"]

    def choose_checks(self, app, vers, a, rng):
        if a["adverse"]:
            return []
        extra = ["field_visit"] if max(v["round"] for v in vers) == 1 and rng.random() < .05 else []
        return list(dict.fromkeys(self._open(vers, a) + extra))

    def saw(self, results):
        pass

    def decide(self, app, vers, a):
        reasons = a["policy_failures"] + a["adverse"]
        if not reasons and self._open(vers, a):
            reasons = [{"code": "UNRESOLVED_AFTER_MAX_ROUNDS", "effect": "reject", "message_th": "ตรวจครบรอบแล้วยังสรุปไม่ได้",
                        "metric": None, "value": None, "threshold": None, "config_key": None}]
        return ("reject" if reasons else "approve"), 0.0, reasons, {}

    def explain(self, f):
        return []

    def remember(self, f, s, rule_reject):
        return {}

    def learn(self, memo, is_fraud, eligible, weight):
        pass

    def without_names(self):
        return copy.deepcopy(self)

    def dump(self):
        return {}

    def restore(self, s):
        pass
