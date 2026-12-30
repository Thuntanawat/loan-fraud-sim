"""Version 4 officer: closes the holes that let fraud through in version 3.

  first checks   the identity of every applicant is checked, whatever the risk score says
  hold           nobody is approved before the last round. Other branches' applications show up a day
                 late, so version 3 approved the first of several applications before it could see the rest.
  know people    a returning customer is judged on the officer's own file about that person (how long ago,
                 how it ended, what an audit found) instead of on the bare fact of an earlier application
  replay         every audit also revises an older audited case, so that lessons are not forgotten
Reward, rules and the false-alarm limit are those of version 3.
"""
import math
from collections import deque
from datetime import datetime

from . import trees
from .officer import Logistic, clip
from .rewarded import RewardedOfficer

SEARCH = "internal_duplicate_search"
# What a second application by the same person looks like, before the officer knows the person.
STRANGER = ("code:DUPLICATE_PERSON", "code:DUPLICATE_COLLATERAL", "code:SHARED_CONTACT", "fail:" + SEARCH, "person_load", "contact_load")


class TreeModel(Logistic):
    """The linear score, learning from every audit, plus trees retrained now and then on what it leaves unexplained."""

    def __init__(self, lr, l2, cfg):
        super().__init__(lr, l2)
        self.cfg, self.forest, self.n = cfg, [], 0
        self.past = deque(maxlen=cfg["trees_memory"])       # audited cases: (features, fraud, weight)

    def odds(self, f):
        return clip(sum(self.w.get(k, 0.0) * v for k, v in f.items()), -30, 30)

    def score(self, f):
        return 1 / (1 + math.exp(-clip(self.odds(f) + trees.total(self.forest, f), -30, 30)))

    def update(self, f, y, weight=1.0):
        self.step(f, (1 / (1 + math.exp(-self.odds(f))) - y) * weight)
        if not self.cfg["trees"]:
            return
        # Trees are not grown on the officer's own rules, which come and go.
        self.past.append(({k: v for k, v in f.items() if v and not k.startswith("rule:")}, y, weight))
        self.n += 1
        if self.n % self.cfg["trees_every"] == 0:
            rows, ys, ws = zip(*self.past)
            self.forest = trees.fit(rows, ys, ws, [self.odds(r) for r in rows], self.n, trees=self.cfg["trees"], depth=self.cfg["trees_depth"],
                                    cuts=self.cfg["trees_cuts"], sample=self.cfg["trees_sample"], rate=self.cfg["trees_rate"])

    def dump(self):
        return dict(super().dump(), forest=self.forest, n=self.n, past=list(self.past))

    def restore(self, s):
        super().restore(s)
        self.forest, self.n = s["forest"], s["n"]
        self.past = deque((tuple(x) for x in s["past"]), maxlen=self.cfg["trees_memory"])


class PreventiveOfficer(RewardedOfficer):
    name = "officer_preventive_v0.4"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.first_checks = list(cfg["first_checks"])
        self.file = {}      # application id -> what the officer noted about it
        self.model = TreeModel(cfg["learning_rate"], cfg["l2"], cfg)

    # ---- the duplicate search is free and repeated by the hold, so it takes no room among the extra checks
    @staticmethod
    def extra(vers):
        return sum(v["round"] > 1 and v["check_type"] != SEARCH for v in vers)

    def _first_look(self, vers):
        return max(v["round"] for v in vers) == 1

    def choose_checks(self, app, vers, a, rng):
        picks = super().choose_checks(app, vers, a, rng)
        if not self.cfg["hold_for_branches"]:
            return picks
        picks = [k for k in picks if k != SEARCH]
        if picks or self.model.score(self._f) < self.threshold:     # still open: look again at the other branches
            picks.append(SEARCH)
        return picks

    # ---- what is on file about this person
    def feats(self, app, vers, a):
        f = super().feats(app, vers, a)
        if not self.cfg["know_people"]:
            return f
        found = [v for v in vers if v["check_type"] == SEARCH and v["result"] != "inconclusive"]
        matched = found[-1]["findings"].get("matched_on", {}) if found else {}
        same = [i for i, kinds in matched.items() if "person" in kinds]
        if not same:
            return f
        now, sent = max(v["completed_at"] for v in vers), datetime.fromisoformat(app["submitted_at"])
        known = [self.file[i] for i in same if i in self.file]
        closed = [k for k in known if datetime.fromisoformat(k["closed"]) <= datetime.fromisoformat(now)]
        if len(known) == len(same) and all(k["audit"] is False for k in known):
            # Every earlier application was audited and found honest: a known customer, not a suspect.
            for k in STRANGER:
                f.pop(k, None)
            f["known_customer"] = 1.0
            return f
        f["again"] = 1.0
        f["again_not_on_file"] = clip(float(len(same) - len(known)))
        f["again_many"] = clip(len(same) - 1.0)
        if known:
            hours = min(abs((sent - datetime.fromisoformat(k["sent"])).total_seconds()) for k in known) / 3600
            f["again_hours"] = clip(math.log1p(hours) - 1.5)
            f["again_within_hours"] = float(hours < 5)
        if closed:
            f["again_refused"] = sum(k["refused"] for k in closed) / len(closed)
            f["again_risk"] = max(k["score"] for k in closed) * 2
            f["again_clean"] = float(not any(k["refused"] for k in closed) and len(known) == len(same))
        f["again_was_fraud"] = float(any(k["audit"] is True for k in known))
        return f

    def decide(self, app, vers, a):
        out = super().decide(app, vers, a)
        self._id = app["application_id"]
        self.file[self._id] = {"sent": app["submitted_at"], "closed": max(v["completed_at"] for v in vers), "score": round(out[1], 4),
                               "refused": out[0] != "approve", "audit": None}
        while len(self.file) > self.cfg["recent_applications"]:
            del self.file[next(iter(self.file))]
        return out

    def remember(self, f, s, rule_reject):
        return dict(super().remember(f, s, rule_reject), app=self._id)

    def learn(self, memo, is_fraud, eligible, weight):
        if memo.get("app") in self.file:
            self.file[memo["app"]]["audit"] = bool(is_fraud)
        super().learn(memo, is_fraud, eligible, weight)

    def without_names(self):
        o = super().without_names()
        o.file = {}
        return o

    def dump(self):
        return dict(super().dump(), file=self.file)

    def restore(self, s):
        super().restore(s)
        self.file = s["file"]
