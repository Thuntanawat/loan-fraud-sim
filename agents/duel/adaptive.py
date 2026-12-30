"""Version 6 officer: has targets to meet and changes its way of working when it is about to miss them.

The targets (KPI, config "kpi", all GUESSES) are three shares that must stay low together, so that refusing
everybody is no way to meet them:
  slipped   fraud that was approved
  turned    good customers turned away, whatever the reason
  bad debt  approved loans that stopped being paid within the first months
The officer never sees the true figures. It keeps its own, from audits and from loans that have come of age,
and works through them now and then:
  fraud slips or is rising  alert: learns faster, retrains more often, may make one more check, and uses
                            more of the room under the false-alarm limit
  too many turned away      refuses fewer, first where refusals earn least
                            Also refuses more doubtful payers, as someone who never means to pay shows nothing else
  bad debt well below       refuses fewer doubtful payers, but only while fraud is under control
It also makes every cheap check on every case, looks at finer differences between cases (config "sharper"), and
remembers contacts, vehicles and referrers, not only employers and appraisers, that turned up in frauds.
"""
import math
from collections import deque

from .officer import clip
from .prudent import PrudentOfficer


class AdaptiveOfficer(PrudentOfficer):
    name = "officer_adaptive_v0.6"

    def __init__(self, cfg):
        self.base = cfg = {**cfg, **cfg["sharper"]}
        super().__init__(dict(cfg))         # its own copy: the settings below move with the targets
        self.default.cfg = dict(self.default.cfg)      # its trees keep their own pace
        self.kpi = cfg["kpi"]
        self.audited = deque(maxlen=self.kpi["audits"])         # (fraud, good customer, refused, weight, refused by a lending rule)
        self.matured = deque(maxlen=self.kpi["loans"])          # (went bad, weight)
        self.fast = self.slow = None        # share of fraud that slips, short and long memory
        self.alert = False
        self.alerts = 0

    def offer(self, checks):
        super().offer(checks)
        self.first_checks = [k for k in self.first_checks if k in checks]

    # ---- how it stands against the targets, as far as it can know
    def standing(self):
        fraud = sum(w for f, g, no, w, rule in self.audited if f)
        good = sum(w for f, g, no, w, rule in self.audited if g)
        return {"slipped": sum(w for f, g, no, w, rule in self.audited if f and not no) / fraud if fraud else 0.0,
                "turned": sum(w for f, g, no, w, rule in self.audited if g and no and not rule) / good if good else 0.0,
                "bad_debt": sum(w for b, w in self.matured if b) / max(1e-9, sum(w for b, w in self.matured))}

    def _steer(self):
        k, b, now = self.kpi, self.base, self.standing()
        rising = self.fast is not None and self.fast > self.slow * k["rising"]
        was, self.alert = self.alert, now["slipped"] > k["max_fraud_slipped"] * k["worry"] or rising
        self.alerts += self.alert and not was
        c = self.cfg
        c["trees_every"] = k["alert_trees_every"] if self.alert else b["trees_every"]
        c["rules_every"] = k["alert_rules_every"] if self.alert else b["rules_every"]
        c["max_extra_checks"] = b["max_extra_checks"] + self.alert
        self.model.lr = b["learning_rate"] * (k["alert_learning"] if self.alert else 1)
        # Room for refusing good customers: shrinks when the target for them is missed, never above the limits.
        over = now["turned"] / k["max_good_turned_away"]
        squeeze = min(1.0, max(.4, 1 - (over - 1) * 1.5)) if over > 1 else 1.0
        c["max_false_alarm_rate"] = b["max_false_alarm_rate"] * (max(squeeze, .7) if self.alert else squeeze)
        push = self.alert and over < .95
        c["limit_used"] = k["alert_limit_used"] if push else b["limit_used"]
        c["cost_honest_refused"] = k["alert_cost_honest"] if push else b["cost_honest_refused"]
        # No loan of age yet is not good news.
        spare = self.matured and now["bad_debt"] < k["max_bad_debt"] * k["worry"]
        # Someone who never means to pay shows nothing but doubtful ability, so both alarms call for the same.
        strict = over < .95 and (self.alert or now["bad_debt"] > k["max_bad_debt"] * k["worry"])
        c["max_good_payers_refused"] = b["max_good_payers_refused"] * squeeze * (k["alert_payer_room"] if strict else 1 if self.alert else .7 if spare else 1)
        c["cost_good_payer_refused"] = b["cost_good_payer_refused"] * (k["alert_payer_cost"] if strict else 1)

    # ---- signs
    @staticmethod
    def _links(app):
        """Who and what ties applications together: contacts, the vehicle, whoever sent the customer."""
        p, sent = app["applicant"], (app.get("referral") or {}).get("referrer_id")
        return ["phone:" + p["phone_hash"], "address:" + p["address_hash"], "asset:" + app["collateral"]["collateral_id"]] + (["referrer:" + sent] if sent else [])

    def _who(self, app):
        links = self._links(app)
        return (*super()._who(app), links[2], links[3] if len(links) > 3 else "")

    def feats(self, app, vers, a):
        f = super().feats(app, vers, a)
        phone, address, asset, *sent = self._links(app)
        f["contact_record"] = max(self.record.get(phone, .1), self.record.get(address, .1)) * 3
        f["asset_record"], f["asset_load"] = self.record.get(asset, .1) * 3, clip(self.count[asset] * .5)
        hold = app["collateral"].get("holding")
        if hold:            # worlds where vehicles may be lent by a ring
            f["referrer_record"] = self.record.get(sent[0], .1) * 3 if sent else 0.0
            f["referrer_load"] = clip(self.count[sent[0]] * .2) if sent else 0.0
            f["sent_by:" + app["referral"]["type"]] = 1.0
            f["bought_from:" + hold["acquired_from"]] = 1.0
            f["held_short"] = clip(1.5 - math.log1p(hold["months_held"]) / 2)
            for v in vers:
                x = v["findings"]
                if x.get("last_transfer_days") is not None:
                    f["moved_lately"] = clip(2 - math.log1p(x["last_transfer_days"]) / 3)
        return f

    def decide(self, app, vers, a):
        out = super().decide(app, vers, a)
        self._ids = self._ids + self._links(app)
        return out

    # ---- learning
    def remember(self, f, s, rule_reject):
        # What an ordinary lending rule refuses is not the officer's doing.
        return dict(super().remember(f, s, rule_reject), policy=bool(rule_reject))

    def learn(self, memo, is_fraud, eligible, weight):
        super().learn(memo, is_fraud, eligible, weight)
        slipped = is_fraud and not memo["no"]
        self.audited.append((bool(is_fraud), bool(eligible and not is_fraud), bool(memo["no"]), weight, memo["policy"]))
        if is_fraud:
            for name, speed in (("fast", .01), ("slow", .002)):
                old = getattr(self, name)
                setattr(self, name, float(slipped) if old is None else old + min(.2, speed * weight) * (slipped - old))
        if self.kpi["steer"] and self.seen % self.cfg["threshold_every"] == 0 and self.seen >= 1000:
            self._steer()

    def learn_loan(self, memo, defaulted):
        super().learn_loan(memo, defaulted)
        self.matured.append((bool(defaulted), 1.0))

    def without_names(self):
        o = super().without_names()
        o.record = {}
        return o

    def dump(self):
        return dict(super().dump(), audited=list(self.audited), matured=list(self.matured), fast=self.fast, slow=self.slow,
                    alert=self.alert, alerts=self.alerts, now={k: self.cfg[k] for k in self.MOVING}, lr=self.model.lr)

    MOVING = ("trees_every", "rules_every", "max_extra_checks", "max_false_alarm_rate", "max_good_payers_refused", "cost_good_payer_refused", "limit_used", "cost_honest_refused")

    def restore(self, s):
        super().restore(s)
        self.audited = deque((tuple(x) for x in s["audited"]), maxlen=self.audited.maxlen)
        self.matured = deque((tuple(x) for x in s["matured"]), maxlen=self.matured.maxlen)
        self.fast, self.slow, self.alert, self.alerts = s["fast"], s["slow"], s["alert"], s["alerts"]
        self.cfg.update(s["now"])
        self.model.lr = s["lr"]
