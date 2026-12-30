"""Version 2 officer: writes its own explicit rules on top of the version 1 score.

Life of a rule
  proposed  found in audited approved loans that turned out to be fraud
  on trial  watched on later cases only, without affecting any decision
  active    refuses applications; only rules that proved themselves on trial
  advisory  no longer precise enough to refuse alone; it only adds to the risk score
Rules and score share one limit on false alarms, so a rule must be more precise than
the refusals the score would make with the same room. A rule whose fraud disappears is kept: taking it away would reopen the hole.
Nothing here uses the hidden truth before an audit reveals it.
"""
import math
from collections import Counter, deque

from .officer import LearningOfficer, clip, features

SKIP = ("bias", "rule:")
THAI = {
    "tamper_max": "คะแนนแก้ไขเอกสารสูงสุด", "tamper_mean": "คะแนนแก้ไขเอกสารเฉลี่ย", "low_legibility": "เอกสารอ่านยาก",
    "appraisal_over_reference": "ราคาประเมินเทียบราคากลาง", "doc_income_gap": "รายได้ที่แจ้งสูงกว่าเอกสาร", "debt_share": "หนี้ที่แจ้งต่อรายได้",
    "no_debt_declared": "แจ้งว่าไม่มีหนี้", "short_employment": "อายุงานไม่ถึง 1 ปี", "ltv": "LTV", "dsr": "DSR",
    "requested_amount": "วงเงินที่ขอ", "hidden_debt": "หนี้ที่ไม่ได้แจ้ง", "income_gap": "รายได้ที่แจ้งสูงกว่าที่ตรวจพบ",
    "value_gap": "ราคาประเมินสูงกว่าการประเมินซ้ำ", "owner_mismatch": "ชื่อเจ้าของไม่ตรง",
    "employer_load": "จำนวนผู้ขอกู้จากนายจ้างเดียวกันช่วงหลัง", "contact_load": "จำนวนผู้ขอกู้ที่ใช้เบอร์หรือที่อยู่เดียวกันช่วงหลัง",
    "appraiser_lean": "ผู้ประเมินรายนี้ให้ราคาสูงกว่าผู้ประเมินอื่น", "person_load": "จำนวนใบสมัครของคนเดียวกันช่วงหลัง",
    "recent_inquiries": "จำนวนครั้งที่ยื่นกู้ที่อื่นช่วงหลัง", "new_address": "เพิ่งย้ายที่อยู่ (ค่าแปลง)", "cash_surplus": "เงินเหลือต่อรายได้",
    "again": "คนเดิมเคยยื่นแล้ว", "again_not_on_file": "จำนวนใบของคนเดิมที่เพิ่งพบและยังไม่มีในแฟ้ม", "again_many": "จำนวนใบก่อนหน้าของคนเดิม ลบ 1",
    "again_hours": "ระยะห่างจากใบก่อนของคนเดิม (ค่าแปลง)", "again_within_hours": "คนเดิมยื่นซ้ำภายใน 5 ชั่วโมง", "again_refused": "สัดส่วนใบก่อนที่ถูกปฏิเสธ",
    "again_risk": "คะแนนเสี่ยงสูงสุดของใบก่อน", "again_clean": "ใบก่อนของคนเดิมผ่านทั้งหมด", "again_was_fraud": "คนเดิมเคยถูกตรวจพบทุจริต",
    "known_customer": "ลูกค้าเก่าที่ตรวจแล้วว่าสุจริต",
    "asked_too_much": "ขอวงเงินเกินที่เกณฑ์ให้ได้ (ค่าแปลง)", "contact_record": "สัดส่วนทุจริตที่เคยพบของเบอร์หรือที่อยู่นี้", "asset_record": "สัดส่วนทุจริตที่เคยพบของหลักประกันชิ้นนี้",
    "asset_load": "จำนวนใบสมัครที่ใช้หลักประกันชิ้นนี้ช่วงหลัง", "referrer_record": "สัดส่วนทุจริตที่เคยพบของผู้แนะนำรายนี้",
    "referrer_load": "จำนวนใบสมัครจากผู้แนะนำรายนี้ช่วงหลัง", "held_short": "ถือครองรถมาไม่นาน (ค่าแปลง)", "moved_lately": "เพิ่งโอนชื่อในทะเบียน (ค่าแปลง)",
    "employer_record": "สัดส่วนทุจริตที่เคยพบของนายจ้างรายนี้", "appraiser_record": "สัดส่วนทุจริตที่เคยพบของผู้ประเมินรายนี้",
}
PREFIX = {"over:": "เกินเกณฑ์: ", "sent_by:": "ผู้แนะนำ: ", "bought_from:": "ได้รถมาจาก: ", "job:": "อาชีพ ", "asset:": "หลักประกัน ", "code:": "พบสัญญาณ ", "pass:": "ผ่านการตรวจ ", "fail:": "ไม่ผ่านการตรวจ ",
          "inconclusive:": "ตรวจแล้วสรุปไม่ได้ ", "income_for_job:": "ระดับรายได้ของอาชีพ "}
UNSCALE = {"tamper_max": 2, "tamper_mean": 4, "appraisal_over_reference": 4, "doc_income_gap": 3, "debt_share": 3, "ltv": 2, "dsr": 2,
           "hidden_debt": 8, "employer_load": .2, "contact_load": .5, "person_load": .5, "appraiser_lean": 5, "employer_record": 3, "appraiser_record": 3, "contact_record": 3, "asset_record": 3, "asset_load": .5, "referrer_record": 3, "referrer_load": .2, "again_risk": 2, "recent_inquiries": .5, "cash_surplus": 3, "income_gap": 3, "value_gap": 4}


JOB = {"salaried": "พนักงานเงินเดือน", "government": "ข้าราชการ", "business_owner": "เจ้าของกิจการ", "freelance": "ฟรีแลนซ์",
       "farmer": "เกษตรกร", "driver": "คนขับรถ", "daily_wage": "รับจ้างรายวัน"}
ASSET = {"motorcycle": "มอเตอร์ไซค์", "car": "รถยนต์", "pickup": "กระบะ", "truck_10w": "สิบล้อ", "farm_vehicle": "รถเกษตร",
         "land": "ที่ดิน", "housing": "ที่อยู่อาศัย"}
CHECK = {"credit_bureau": "เครดิตบูโร", "internal_duplicate_search": "ค้นใบสมัครซ้ำ", "registry_lookup": "ทะเบียนกรรมสิทธิ์",
         "identity_check": "ยืนยันตัวตน", "employer_callback": "โทรหานายจ้าง", "income_crosscheck": "ตรวจรายได้",
         "second_appraisal": "ประเมินซ้ำ", "field_visit": "ลงพื้นที่", "previous_owner_check": "ถามเจ้าของเดิม", "income_issuer_check": "ถามผู้ออกเอกสารรายได้"}
OTHER = {"none": "ไม่มี", "dealer": "เต็นท์รถ", "agent": "นายหน้า", "customer": "ลูกค้าเดิม", "new": "ป้ายแดง", "private": "ซื้อต่อจากบุคคล", "family": "คนในครอบครัว"}
MESSAGES = {}       # signal code -> Thai text, filled in from the simulated lender


def thai(name):
    return JOB.get(name) or ASSET.get(name) or CHECK.get(name) or OTHER.get(name) or MESSAGES.get(name) or name


def fires(rule, f):
    return all((f.get(k, 0.0) >= x) if op == ">=" else (f.get(k, 0.0) < x) for k, op, x in rule["if"])


def readable(rule):
    out = []
    for k, op, x in rule["if"]:
        side = "ตั้งแต่" if op == ">=" else "ต่ำกว่า"
        if k.startswith("income_for_job:") and x:
            out.append(f"อาชีพ{thai(k[15:])}ที่แจ้งรายได้{side} {20000 * math.exp(x):,.0f} บาท" if op == ">=" else
                       f"ไม่ใช่{thai(k[15:])}ที่แจ้งรายได้ตั้งแต่ {20000 * math.exp(x):,.0f} บาท")
            continue
        if k == "requested_amount":
            out.append(f"ขอวงเงิน{side} {200000 * math.exp(x):,.0f} บาท")
            continue
        name = THAI.get(k)
        if name is None:
            pre = next((p for p in PREFIX if k.startswith(p)), "")
            name = PREFIX.get(pre, "") + thai(k[len(pre):])
            if x in (.5, 1.0) and pre != "income_for_job:":
                out.append(name if op == ">=" else "ไม่" + ("ใช่" if pre in ("job:", "asset:") else "มี: ") + name)
                continue
        if x == .5 and k in ("no_debt_declared", "short_employment", "owner_mismatch", "again", "again_within_hours", "again_clean", "again_was_fraud", "known_customer"):
            out.append(name if op == ">=" else "ไม่ใช่: " + name)
            continue
        out.append(f"{name} {side} {x / UNSCALE.get(k, 1):.2f}")
    return " และ ".join(out)


def low(wins, n):
    """Cautious estimate of a share: lower end of a 90% Wilson interval."""
    if not n:
        return 0.0
    z, p = 1.64, wins / n
    return (p + z * z / (2 * n) - z * (p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / (1 + z * z / n)


class RuleMakingOfficer(LearningOfficer):
    name = "officer_rule_maker_v0.2"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.rules, self.next_id = [], 1
        self.approved = deque(maxlen=cfg["rule_memory"])   # audited approved loans: (features, fraud, amount)
        self.bar = cfg["rule_min_precision"]    # precision of the refusals the score would make next
        self.rule_refusals = 0.0    # share of eligible honest applicants refused by rules
        self.recent = deque()       # who applied lately: (employer, phone, address, person)
        self.count = Counter()
        self.lean, self.record = {}, {}     # appraiser -> average gap found; "kind:name" -> share of fraud in audits
        self.log = []           # what happened to which rule, for the report

    def live(self, state):
        return [r for r in self.rules if r["state"] == state]

    # ---- memory across applications: patterns that no single file shows
    @staticmethod
    def _who(app):
        p = app["applicant"]
        return (f"employer:{p['employer_name']}" if p["employer_name"] else "", "phone:" + p["phone_hash"],
                "address:" + p["address_hash"], "person:" + p["national_id"])

    def feats(self, app, vers, a):
        f = features(app, vers, a)
        emp, phone, addr, person = self._who(app)[:4]
        appr = app["collateral"]["appraisal"]["appraiser_id"]
        f["employer_load"] = clip(self.count[emp] * .2) if emp else 0.0
        f["contact_load"] = clip(max(self.count[phone], self.count[addr]) * .5)
        f["person_load"] = clip(self.count[person] * .5)
        f["appraiser_lean"] = clip(self.lean.get(appr, 0.0) * 5)
        f["employer_record"] = self.record.get(emp, .1) * 3 if emp else 0.0
        f["appraiser_record"] = self.record.get("appraiser:" + appr, .1) * 3
        for r in self.rules:
            if r["state"] in ("active", "advisory") and fires(r, f):
                f["rule:" + r["id"]] = 1.0
        return f

    def _file(self, app, vers):
        who = self._who(app)
        self.recent.append(who)
        self.count.update(w for w in who if w)
        if len(self.recent) > self.cfg["recent_applications"]:
            for w in self.recent.popleft():
                if w:
                    self.count[w] -= 1
                    if not self.count[w]:
                        del self.count[w]
        ap = app["collateral"]["appraisal"]
        for v in vers:
            if "appraised_value" in v["findings"]:
                gap = 1 - v["findings"]["appraised_value"] / max(ap["appraised_value"], 1)
                old = self.lean.get(ap["appraiser_id"], 0.0)
                self.lean[ap["appraiser_id"]] = old + .1 * (gap - old)

    def choose_checks(self, app, vers, a, rng):
        picks = super().choose_checks(app, vers, a, rng)
        # A rule that objects to a check nobody has made asks for that check instead of refusing blindly.
        done = {v["check_type"] for v in vers}
        need = [k for r in self.live("active") if fires(r, self._f) for k in self.checks
                if k not in done and k not in picks and any(c[0] == "pass:" + k and c[1] == "<" for c in r["if"])]
        room = self.cfg["max_extra_checks"] + self.cfg["rule_extra_checks"] - self.extra(vers) - len(picks)
        return picks + list(dict.fromkeys(need))[:max(0, room)]

    def decide(self, app, vers, a):
        outcome, s, reasons, f = super().decide(app, vers, a)
        self._amount, self._score_ok = app["loan"]["requested_amount"], outcome == "approve"
        self._hit = [r["id"] for r in self.live("active") if fires(r, f)]
        self._ids = [w for w in (self._who(app)[0], "appraiser:" + app["collateral"]["appraisal"]["appraiser_id"]) if w]
        self._file(app, vers)
        for r in self.live("active"):
            if r["id"] in self._hit:
                reasons.append({"code": "OFFICER_RULE", "effect": "reject", "message_th": readable(r), "metric": "rule",
                                "value": None, "threshold": None, "config_key": r["id"]})
        return ("reject" if reasons else "approve"), s, reasons, f

    def remember(self, f, s, rule_reject):
        memo = super().remember(f, s, rule_reject)
        memo.update(hit=self._hit, alone=self._score_ok and not rule_reject, amount=self._amount, after=self.next_id, ids=self._ids)
        return memo

    def learn(self, memo, is_fraud, eligible, weight):
        super().learn(memo, is_fraud, eligible, weight)
        f, honest = memo["f"], eligible and not is_fraud
        for w in memo["ids"]:
            old = self.record.pop(w, .1)        # moved to the end: the oldest names are forgotten first
            self.record[w] = old + min(.5, .05 * weight) * (is_fraud - old)
        while len(self.record) > 2000:
            del self.record[next(iter(self.record))]
        if honest:
            self.rule_refusals += .002 * weight * (bool(memo["alone"] and memo["hit"]) - self.rule_refusals)
        if memo["alone"]:
            # The score alone would have approved it: this shows what a rule adds.
            for r in self.rules:
                watch = r["state"] == "trial" and not memo["hit"] and int(r["id"][2:]) < memo["after"]
                if (watch and fires(r, f)) or (r["state"] == "active" and r["id"] in memo["hit"]):
                    r["fraud"] += weight * is_fraud
                    r["honest"] += weight * honest
                    r["n"] += 1
                    r["saved"] += weight * is_fraud * memo["amount"] * self.cfg["loss_share"]
                    r["lost"] += weight * honest * memo["amount"] * self.cfg["margin_share"]
                if watch:
                    r["watched"] += 1
                    r["watched_honest"] += honest
            if not memo["hit"]:
                self.approved.append((f, bool(is_fraud), bool(honest), memo["amount"]))
        if self.seen % self.cfg["rules_every"] == 0:
            self._judge_rules()
            self._propose()

    def _note(self, r, what):
        self.log.append({"at_audit": self.seen, "rule": r["id"], "event": what, "text": readable(r),
                         "fraud": round(r["fraud"], 1), "honest": round(r["honest"], 1)})
        self.log = self.log[-2000:]

    def _set_bar(self):
        """Among approved loans, those with the highest scores: how many are fraud?"""
        good = sum(w for _, fraud, ok, rule, hit, w in self.buf if ok and not fraud)
        room, bad, fine = good * .01, 0.0, 0.0
        for s, fraud, ok, rule, hit, w in sorted((x for x in self.buf if not x[3] and not x[4] and x[0] < self.threshold), reverse=True):
            bad += w * fraud
            fine += w * (ok and not fraud)
            if fine > room:
                break
        now = max(self.cfg["rule_min_precision"], min(.8, bad / (bad + fine))) if bad + fine else self.cfg["rule_min_precision"]
        self.bar += .3 * (now - self.bar)

    def _judge_rules(self):
        self._set_bar()
        c = self.cfg
        for r in self.live("trial"):
            total = r["fraud"] + r["honest"]
            if r["n"] >= c["rule_min_cases"] and low(r["fraud"], total) >= self.bar \
                    and r["saved"] > r["lost"] and r["watched_honest"] and r["honest"] / r["watched_honest"] <= c["rule_max_false_alarm"]:
                r["state"], r["trial"] = "active", {"fraud": r["fraud"], "honest": r["honest"], "watched_honest": r["watched_honest"]}
                self._note(r, "active")
                r["fraud"] = r["honest"] = r["saved"] = r["lost"] = r["n"] = 0
            elif (r["n"] >= 2 * c["rule_min_cases"] and r["fraud"] / max(total, 1e-9) < c["rule_min_precision"]) or r["watched"] > c["rule_trial_max"]:
                r["state"] = "dropped"
                self._note(r, "dropped")
        for r in self.live("active"):
            r["fraud"], r["honest"], r["saved"], r["lost"] = (r[k] * c["rule_forget"] for k in ("fraud", "honest", "saved", "lost"))
            if r["honest"] >= 5 and (r["lost"] > r["saved"] or r["fraud"] / (r["fraud"] + r["honest"]) < self.bar * .8):
                r["state"] = "advisory"
                self._note(r, "advisory")
        # The weakest rules go first when together they refuse too many honest applicants.
        over = self.rule_refusals > c["rules_false_alarm_budget"]
        while len(self.live("active")) > c["rules_max"] or (over and self.live("active")):
            over = False
            r = min(self.live("active"), key=lambda r: ((r["saved"] + 1) / (r["lost"] + 1), r["trial"]["fraud"]))
            r["state"] = "advisory"
            self._note(r, "advisory")
        keep = self.live("trial") + self.live("active")
        spare = [r for r in self.rules if r["state"] == "advisory"]
        for r in spare[:-40]:
            r["state"] = "dropped"
        self.rules = [r for r in self.rules if r["state"] == "dropped"][-200:] + spare[-40:] + keep
        known = {"rule:" + r["id"] for r in self.rules if r["state"] in ("active", "advisory")}
        for d in (self.model.w, self.model.g, *(x for m in self.find.values() for x in (m.w, m.g))):
            for k in [k for k in d if k.startswith("rule:") and k not in known]:
                del d[k]

    def _propose(self):
        """Looks for conditions that single out fraud among loans that were approved."""
        c, rows = self.cfg, list(self.approved)
        fraud = sum(1 << i for i, r in enumerate(rows) if r[1])
        honest = sum(1 << i for i, r in enumerate(rows) if r[2])
        if fraud.bit_count() < c["rule_min_cases"] or len(self.live("trial")) >= c["rules_on_trial"]:
            return
        # One bit per loan, so counting a combination is a single AND.
        tests, names = [], sorted({k for r in rows for k in r[0]})
        for k in names:
            if k.startswith(SKIP):   # rules are not built from rules
                continue
            v = [r[0].get(k, 0.0) for r in rows]
            vals = sorted(set(v))
            if len(vals) < 2:
                continue
            some = sorted(y for y in v if y) or [0.0]       # most loans lack most signs; cut among those that have one
            cuts = [.5] if set(vals) <= {0.0, 1.0} else sorted({some[int(len(some) * q)] for q in (.1, .25, .5, .75, .9, .96)} - {vals[0]})
            for x in cuts:
                up = int("".join("1" if y >= x else "0" for y in reversed(v)), 2)
                tests += [((k, ">=", x), up), ((k, "<", x), ~up & ((1 << len(rows)) - 1))]

        def worth(mask):
            a, b = (mask & fraud).bit_count(), (mask & honest).bit_count()
            return low(a, a + b) ** 2 * a ** .5 if a >= c["rule_min_cases"] else 0
        beam, found = [((), (1 << len(rows)) - 1)], []
        for _ in range(c["rule_conditions"]):
            step = {}
            for conds, mask in beam:
                for t, m in tests:
                    if any(t[0] == u[0] and t[1] == u[1] for u in conds):
                        continue
                    w = worth(mask & m)
                    if w:
                        step[tuple(sorted(conds + (t,)))] = (w, mask & m)
            best, used = [], Counter()
            for conds, v in sorted(step.items(), key=lambda kv: (-kv[1][0], kv[0])):
                if all(used[t[0]] < 6 for t in conds):      # keeps one strong sign from crowding out the rest
                    used.update(t[0] for t in conds)
                    best.append((conds, v))
                    if len(best) == 25:
                        break
            beam = [(k, v[1]) for k, v in best]
            found += [(v[0], k, v[1]) for k, v in best]
        covered = [sum(1 << i for i, r in enumerate(rows) if fires(u, r[0])) for u in self.live("trial") + self.live("active")]
        for w, conds, mask in sorted(found, key=lambda t: (-t[0], t[1])):
            a, b = (mask & fraud).bit_count(), (mask & honest).bit_count()
            if len(self.live("trial")) >= c["rules_on_trial"]:
                break
            if a / max(1, a + b) < c["rule_min_precision"] or b / max(1, honest.bit_count()) > c["rule_max_false_alarm"]:
                continue
            if any((mask & m & fraud).bit_count() > .7 * a for m in covered):
                continue        # says the same as a rule we already have
            r = {"id": f"R-{self.next_id:04d}", "if": [list(t) for t in conds], "state": "trial", "born": self.seen, "n": 0, "fraud": 0, "honest": 0,
                 "saved": 0, "lost": 0, "watched": 0, "watched_honest": 0, "trial": None}
            self.next_id += 1
            self.rules.append(r)
            covered.append(mask)
            self._note(r, "trial")

    def summary(self):
        return [dict(r, text=readable(r)) for r in self.rules]

    def without_names(self):
        o = super().without_names()
        o.recent, o.count, o.lean, o.record = deque(), Counter(), {}, {}
        return o

    def dump(self):
        return dict(super().dump(), rules=self.rules, next_id=self.next_id, approved=list(self.approved), log=self.log,
                    rule_refusals=self.rule_refusals, bar=self.bar, recent=list(self.recent), lean=self.lean, record=self.record)

    def restore(self, s):
        super().restore(s)
        self.rules, self.next_id, self.log = s["rules"], s["next_id"], s["log"]
        self.bar = s["bar"]
        self.rule_refusals, self.lean, self.record = s["rule_refusals"], s["lean"], s["record"]
        self.recent = deque(tuple(x) for x in s["recent"])
        self.count = Counter(w for who in self.recent for w in who if w)
        self.approved = deque((tuple(x) for x in s["approved"]), maxlen=self.cfg["rule_memory"])
