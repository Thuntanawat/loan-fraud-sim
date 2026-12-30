"""อ่านผลการจำลองตาม DATA_FORMAT.md (schema 0.1) แล้วรวมเป็น 1 แถวต่อ 1 ใบสมัครที่ตัดสินจบแล้ว

ปัจจัยใน `f` สร้างจากข้อมูลฝั่ง officer/ เท่านั้น:
  1 = พบ, 0 = ตรวจแล้วไม่พบ, ไม่มี key = ไม่ได้ตรวจ (ไม่นับในสถิติ)
"""
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

FILES = {
    "app": "officer/applications.jsonl",
    "doc": "officer/documents_added.jsonl",
    "ver": "officer/verifications.jsonl",
    "dec": "officer/decisions.jsonl",
    "out": "truth/outcomes.jsonl",
    "tru": "truth/ground_truth.jsonl",
}


def features(app, vers, metrics, cfg):
    t, f = cfg["thresholds"], {}

    def put(name, value, test):
        if value is not None:
            f[name] = int(test(value))

    put("ltv_high", metrics.get("ltv"), lambda v: v > t["ltv_high"])
    put("dsr_high", metrics.get("dsr"), lambda v: v > t["dsr_high"])
    scores = [s for d in app.get("documents", [])
              if (s := (d.get("scan") or {}).get("tamper_score")) is not None]
    put("tamper_high", max(scores, default=None), lambda v: v >= t["tamper_high"])
    ap = app.get("collateral", {}).get("appraisal") or {}
    if ap.get("appraised_value") is not None and ap.get("reference_value"):
        put("appraisal_gap", ap["appraised_value"] / ap["reference_value"],
            lambda v: v >= t["appraisal_over_reference"])
    who = app.get("applicant", {})
    put("new_job", who.get("months_in_job"), lambda v: v < t["new_job_months"])
    put("informal_income", who.get("occupation"), lambda v: v in cfg["informal_occupations"])
    for v in vers:
        if v.get("result") in ("pass", "fail"):
            k = "chk_" + v["check_type"]
            f[k] = max(f.get(k, 0), int(v["result"] == "fail"))
    return f


INCOME_DOCS = {"salary_slip": 1.15, "income_certificate": 1.15, "bank_statement": 1.25}   # สูงกว่ารายได้จริงเกินนี้ = เกินความคลาดเคลื่อนปกติ
ALTERED = {"figures_altered": "income_crosscheck", "issuer_did_not_issue": "employer_callback", "owner_altered": "registry_lookup", "lien_hidden": "registry_lookup"}
ISSUER = {"figures_altered", "content_fabricated", "issuer_did_not_issue"}   # โลก v6: ถามผู้ออกเอกสารรายได้ (income_issuer_check) จับได้ด้วย
STATE = {"pass": 1, "inconclusive": 2, "fail": 3}   # 0 = ไม่ได้ตรวจ


def false_documents(docs, truth, kinds, vers):
    """เอกสารที่ไม่จริงของใบสมัครทุจริต: [เอกสาร, แบบการปลอม, ผลของการตรวจที่จับเรื่องนี้ได้, คะแนนร่องรอยแก้ไข]
    รหัสชุดเดียวกับ simulation/loansim/falsification.py  ระบบจำลองถึงรุ่น 5 ไม่ได้บันทึกว่าใบไหนปลอม จึงเทียบข้อมูลในเอกสารกับความจริงที่ซ่อนไว้ และนับเฉพาะที่ยืนยันได้"""
    seen, found, kinds = {}, {}, set(kinds)
    for v in vers:
        seen[v["check_type"]] = max(seen.get(v["check_type"], 0), STATE.get(v.get("result"), 0))

    def put(doc, how, check, d=None):
        score = ((d or {}).get("scan") or {}).get("tamper_score")
        old = found.get((doc, how))
        state = max(seen.get(check, 0), seen.get("income_issuer_check", 0) if how in ISSUER else 0)
        found[doc, how] = [doc, how, state, score if not old or old[3] is None else max(old[3], score or 0)]

    exact = truth.get("true_altered_documents")   # ตั้งแต่โลก v4 บันทึกว่าใบไหนถูกแก้ จึงไม่ต้องอนุมาน
    if exact is None and truth.get("true_transfer_status"):   # โลก v5 ขึ้นไป ว่าง = ไม่มีใบไหนถูกแก้
        exact = []
    for a in exact or []:
        put(a["doc_type"], a["method"], ALTERED.get(a["method"]), next((d for d in docs if d.get("document_id") == a.get("document_id")), None))
    for d in docs:
        t, f = d.get("doc_type"), d.get("fields") or {}
        if t in INCOME_DOCS:
            if "employer_collusion" in kinds:
                put(t, "genuine_but_staged" if t == "bank_statement" else "genuine_by_collusion", "income_crosscheck", d)
            elif "staged_income" in kinds:
                put(t, "genuine_but_staged", "income_crosscheck", d)
            elif t == "salary_slip" and "occupation_fabrication" in kinds:
                put(t, "issuer_did_not_issue", "employer_callback", d)
            elif exact is None and "document_forgery" in kinds and kinds & {"income_inflation", "occupation_fabrication"} and truth.get("true_monthly_income") and (f.get("monthly_income") or 0) > truth["true_monthly_income"] * INCOME_DOCS[t]:
                put(t, "figures_altered", "income_crosscheck", d)
        elif t in ("vehicle_registration", "title_deed"):
            # ความจริงคือคนอื่นเป็นเจ้าของ แต่เอกสารเป็นชื่อผู้กู้
            if exact is None and truth.get("true_owner") == 0 and f.get("owner_national_id") and f["owner_national_id"] == d.get("holder_national_id"):
                put(t, "owner_altered", "registry_lookup", d)
        elif t == "national_id_card" and "identity_misuse" in kinds:
            put(t, "belongs_to_other", "identity_check", d)
    title = next((d for d in docs if d.get("doc_type") == "vehicle_registration"), None)
    if "vehicle_ring" in kinds and truth.get("true_transfer_status") == "registered" and title and ("vehicle_registration", "owner_altered") not in found:
        put("vehicle_registration", "sham_transfer", "previous_owner_check", title)
    if exact is None and kinds == {"document_forgery"}:   # โลก v2.1 ขึ้นไปทิ้งร่องรอยไว้ แต่ไม่ได้บันทึกว่าใบไหน
        put("income_doc", "content_fabricated", None)
    if "appraiser_collusion" in kinds:
        put("appraisal_report", "genuine_by_collusion", "second_appraisal")
    elif "collateral_overvaluation" in kinds:
        put("appraisal_report", "value_inflated", "second_appraisal")
    return list(found.values())


def to_round(app, vers, dec, out, cfg):
    m = dec.get("metrics") or {}
    refused = out.get("offer_accepted") in (0, False) and out.get("offer_accepted") is not None   # อนุมัติแล้วแต่ลูกค้าไม่รับ จึงไม่เกิดสินเชื่อ
    # ผลตรวจที่มาหลังคำตัดสินไม่ใช่สิ่งที่เจ้าหน้าที่รู้ตอนนั้น จึงไม่นับเป็นปัจจัย
    end = datetime.fromisoformat(dec["decided_at"])
    vers = [v for v in vers if not v.get("completed_at") or datetime.fromisoformat(v["completed_at"]) <= end]
    return {
        "id": app["application_id"], "case": out.get("case_id"), "t": dec.get("decided_at"),
        "col": app["collateral"]["type"], "br": app.get("branch_id"),
        "ltv": m.get("ltv"), "dsr": m.get("dsr"), "irr": m.get("irr"),
        "fraud": int(bool(out["is_fraud"])), "strat": sorted(out.get("fraud_types") or []),
        "res": out["result"], "win": out.get("winner"), "codes": out.get("decisive_codes") or [],
        "loss": out.get("loss_exposure_thb") or 0, "by": dec.get("decided_by"), "amt": 0 if refused else dec.get("approved_amount") or 0,   # วงเงินที่อนุมัติ, 0 = ไม่อนุมัติ หรือลูกค้าไม่รับข้อเสนอ
        **({"no": 1} if refused else {}),
        "f": features(app, vers, m, cfg),
        # วงเงินที่ขอของทุจริตที่ถูกบล็อก ใช้เทียบกับวงเงินที่หลุด
        **({"ask": app["loan"]["requested_amount"]} if out["is_fraud"] and not dec.get("approved_amount")
           and (app.get("loan") or {}).get("requested_amount") else {}),
        # รหัสกฎที่ Agent เจ้าหน้าที่สร้างเองและใช้ปฏิเสธเคสนี้
        **({"ru": ru} if (ru := sorted({r["config_key"] for r in dec.get("reasons") or []
                                        if r.get("code") == "OFFICER_RULE" and r.get("config_key")})) else {}),
        # เอกสารที่ไม่จริง มีเฉพาะแหล่งข้อมูลที่ให้เฉลยรายใบ
        **({"fd": false_documents(app.get("documents") or [], out["truth"], out.get("fraud_types") or [], vers)} if out["is_fraud"] and out.get("truth") else {}),
        # สุจริตที่ควรผ่านตามความจริงหรือไม่ (1/0) ไม่มี key = แหล่งข้อมูลไม่ได้บอก
        **({"el": int(out["eligible_on_truth"])} if out.get("eligible_on_truth") is not None else {}),
    }


class RunReader:
    """ตามอ่าน (tail) โฟลเดอร์ run เดียว เรียก poll() ซ้ำได้เรื่อย ๆ"""

    def __init__(self, run_dir, cfg):
        self.dir, self.cfg = Path(run_dir), cfg
        self.pos = dict.fromkeys(FILES, 0)
        self.app, self.doc, self.ver, self.dec, self.out, self.tru = {}, {}, {}, {}, {}, {}
        self.bad_lines = 0

    def _new(self, key):
        p = self.dir / FILES[key]
        if not p.exists():
            return
        with p.open("rb") as fh:
            fh.seek(self.pos[key])
            for line in fh:
                if not line.endswith(b"\n"):
                    break  # ผู้เขียนยังเขียนบรรทัดนี้ไม่จบ รอรอบหน้า
                self.pos[key] += len(line)
                if line.strip():
                    try:
                        yield json.loads(line)
                    except ValueError:
                        self.bad_lines += 1

    def truncated(self):
        return any((self.dir / f).exists() and (self.dir / f).stat().st_size < self.pos[k]
                   for k, f in FILES.items())

    def poll(self):
        # อ่าน outcome ก่อน: ข้อมูลอื่นของใบสมัครนั้นถูกเขียนก่อนแล้ว จึงไม่ตกผลตรวจ
        for o in self._new("out"):
            self.out[o["application_id"]] = o
        for a in self._new("app"):
            self.app[a["application_id"]] = a
        for d in self._new("doc"):   # เอกสารที่ผู้กู้ส่งเพิ่มก่อนตัดสินรอบสุดท้าย
            self.doc.setdefault(d["application_id"], []).extend(d.get("documents") or [])
        for t in self._new("tru"):
            self.tru[t["application_id"]] = {k: t.get(k) for k in ("true_monthly_income", "true_owner", "true_altered_documents", "true_transfer_status")}
        for v in self._new("ver"):
            self.ver.setdefault(v["application_id"], []).append(v)
        for d in self._new("dec"):
            if d.get("is_final"):
                self.dec[d["application_id"]] = d
        rows = []
        for i in [i for i in self.out if i in self.app and i in self.dec]:
            app = self.app.pop(i)
            app["documents"] = (app.get("documents") or []) + self.doc.pop(i, [])
            self.out[i]["truth"] = self.tru.pop(i, None)
            rows.append(to_round(app, self.ver.pop(i, []), self.dec.pop(i),
                                 self.out.pop(i), self.cfg))
        return rows


class DbReader:
    """อ่านฐานข้อมูล knowledge (knowledge/SCHEMA.md 0.1) แบบ read-only ตาม seq"""

    def __init__(self, path, cfg):
        self.path, self.cfg, self.seq, self.bad_lines = Path(path), cfg, 0, 0
        self.con = sqlite3.connect(f"{self.path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        # มีผลจริงแม้รอบเดียว จะไม่ปนข้อมูลตัวอย่าง
        self.sample = not self.has_real()

    def has_real(self):
        return bool(self.con.execute("SELECT EXISTS(SELECT 1 FROM truth_outcome JOIN run USING (run_id) WHERE is_sample = 0)").fetchone()[0])

    def truncated(self):
        last = self.con.execute("SELECT COALESCE(MAX(seq), 0) FROM truth_outcome").fetchone()[0]
        return last < self.seq or (self.sample and self.has_real())

    def total(self):
        """จำนวนรอบจริงทั้งหมด (รวม, ทุจริต) นับรอบที่สุ่มไม่เก็บรายละเอียดด้วย"""
        n = fraud = 0
        for (run,) in self.con.execute("SELECT run_id FROM run WHERE is_sample = ?", (int(self.sample),)).fetchall():
            a = self.con.execute("SELECT SUM(n), SUM(CASE WHEN result LIKE 'fraud%' THEN n ELSE 0 END) FROM kn_rollup WHERE run_id = ?", (run,)).fetchone()
            if a[0] is None:   # run ที่ import จากไฟล์ไม่มี rollup และเก็บครบทุกรอบ
                a = self.con.execute("SELECT SUM(sample_weight), SUM(sample_weight * is_fraud) FROM truth_label JOIN truth_outcome USING (run_id, application_id) WHERE run_id = ?", (run,)).fetchone()
            n, fraud = n + (a[0] or 0), fraud + (a[1] or 0)
        return round(n), round(fraud)

    def progress(self):
        """ความก้าวหน้าของเจ้าหน้าที่: แบ่งเคสทุจริตของ run ล่าสุดเป็น 3 ช่วงเท่า ๆ กันตามวันที่ยื่น
        แต่ละวิธีได้ [ผ่าน, ทั้งหมด] ต่อช่วง ใช้ kn_rollup ซึ่งนับทุกเคส ไม่ใช่เฉพาะที่สุ่มเก็บ"""
        run = self.con.execute("SELECT run_id FROM truth_outcome JOIN run USING (run_id) WHERE is_sample = ? ORDER BY seq DESC LIMIT 1", (int(self.sample),)).fetchone()
        got = run and self.con.execute(
            "SELECT day, fraud_types, result, SUM(n) n FROM kn_rollup WHERE run_id = ? AND result LIKE 'fraud%' GROUP BY 1, 2, 3 ORDER BY 1", (run[0],)).fetchall()
        if not got:
            return None
        per_day = {}
        for r in got:
            per_day[r["day"]] = per_day.get(r["day"], 0) + r["n"]
        total, seen, third = sum(per_day.values()), 0, {}
        for d, n in per_day.items():
            third[d], seen = min(2, 3 * seen // total), seen + n
        types, sets = {}, {}
        for r in got:
            kinds = json.loads(r["fraud_types"])
            for table, key in [(sets, "+".join(sorted(kinds)))] + [(types, k) for k in kinds]:
                c = table.setdefault(key, [[0, 0], [0, 0], [0, 0]])[third[r["day"]]]
                c[0] += r["n"] * (r["result"] == "fraud_approved")
                c[1] += r["n"]
        return {"types": types, "sets": {k: v for k, v in sets.items() if min(v[0][1], v[2][1]) >= 20}}

    def rings(self, keep=40):
        """ขบวนการจัดหารถของ run ล่าสุด (โลก v5 ขึ้นไป) นับถ่วงน้ำหนักให้ตรงกับจำนวนใบจริง
        links = [ประเภทผู้แนะนำ, ผู้แนะนำ, สาขา, ใบสมัคร, ผ่าน]; referrers = ผู้แนะนำ → ใบทั้งหมดที่ส่ง รวมลูกค้าสุจริต"""
        if "true_ring_id" not in {c[1] for c in self.con.execute("PRAGMA table_info(v_round)")}:
            return None
        run = self.con.execute("SELECT run_id FROM truth_outcome JOIN run USING (run_id) WHERE is_sample = ? ORDER BY seq DESC LIMIT 1", (int(self.sample),)).fetchone()
        out = {}
        for r in run and self.con.execute(
                """SELECT true_ring_id id, referral_type kind, referrer_id ref, branch_id br, SUM(sample_weight) n,
                          SUM((result = 'fraud_approved') * sample_weight) k, COUNT(*) kept,
                          SUM(COALESCE(collateral_outcome IN ('missing', 'claimed'), 0) * sample_weight) lost,
                          SUM(COALESCE(credit_loss_thb, 0) * sample_weight) loss
                   FROM v_round WHERE run_id = ? AND true_ring_id IS NOT NULL GROUP BY 1, 2, 3, 4""", (run[0],)).fetchall() or []:
            g = out.setdefault(r["id"], {"id": r["id"], "n": 0, "k": 0, "kept": 0, "lost": 0, "loss": 0, "links": []})
            for c in ("n", "k", "kept", "lost", "loss"):
                g[c] += r[c]
            g["links"].append([r["kind"] or "none", r["ref"], r["br"], r["n"], r["k"]])
        if not out:
            return None
        top = sorted(out.values(), key=lambda g: (-g["k"], -g["n"]))[:keep]
        refs = {x[1] for g in top for x in g["links"] if x[1]}
        sent = {r[0]: r[1] for r in self.con.execute(
            "SELECT referrer_id, SUM(sample_weight) FROM v_round WHERE run_id = ? AND referrer_id IS NOT NULL GROUP BY 1", (run[0],)) if r[0] in refs}
        return {"total": len(out), "all": {c: sum(g[c] for g in out.values()) for c in ("n", "k", "lost", "loss")}, "rings": top, "referrers": sent}

    @staticmethod
    def truth(get):
        t = dict(get("*", "truth_label")[0])
        more = json.loads(t.get("extra_json") or "{}")
        exact = t.get("true_altered_documents") or more.get("true_altered_documents")   # เป็นคอลัมน์ตั้งแต่ schema 0.6
        exact = json.loads(exact) if isinstance(exact, str) else exact
        return {**{k: t.get(k) for k in ("true_monthly_income", "true_owner")}, "true_altered_documents": exact,
                "true_transfer_status": t.get("true_transfer_status") or more.get("true_transfer_status")}

    def poll(self, limit=5000):
        rows = []
        for o in self.con.execute(
                """SELECT o.*, a.branch_id, a.occupation, a.months_in_job, a.collateral_type, a.appraised_value, a.reference_value, a.requested_amount, d.decision_id,
                          d.decided_at, d.decided_by, d.approved_amount, d.ltv, d.dsr, d.irr, t.case_id, t.is_fraud, t.sample_weight
                   FROM truth_outcome o JOIN run r USING (run_id)
                   JOIN obs_application a USING (run_id, application_id)
                   JOIN truth_label t USING (run_id, application_id)
                   JOIN obs_decision d ON d.run_id = o.run_id AND d.application_id = o.application_id AND d.is_final = 1
                   WHERE o.seq > ? AND r.is_sample = ? ORDER BY o.seq LIMIT ?""",
                (self.seq, int(self.sample), limit)).fetchall():
            get = lambda cols, table: self.con.execute(
                f"SELECT {cols} FROM {table} WHERE run_id = ? AND application_id = ?", (o["run_id"], o["application_id"])).fetchall()
            app = {"application_id": o["application_id"], "branch_id": o["branch_id"],
                   "loan": {"requested_amount": o["requested_amount"]},
                   "applicant": {"occupation": o["occupation"], "months_in_job": o["months_in_job"]},
                   "collateral": {"type": o["collateral_type"], "appraisal": {
                       "appraised_value": o["appraised_value"], "reference_value": o["reference_value"]}},
                   "documents": [{"document_id": d["document_id"], "scan": {"tamper_score": d["tamper_score"]}, "doc_type": d["doc_type"], "holder_national_id": d["holder_national_id"],
                                  "fields": json.loads(d["fields_json"] or "{}")} for d in get("document_id, tamper_score, doc_type, holder_national_id, fields_json", "obs_document")]}
            dec = {"decided_at": o["decided_at"], "decided_by": o["decided_by"], "approved_amount": o["approved_amount"],
                   "reasons": [dict(r) for r in self.con.execute(
                       "SELECT code, config_key FROM obs_decision_reason WHERE run_id = ? AND decision_id = ? AND code = 'OFFICER_RULE'",
                       (o["run_id"], o["decision_id"]))],
                   "metrics": {k: o[k] for k in ("ltv", "dsr", "irr")}}
            out = {"case_id": o["case_id"], "is_fraud": o["is_fraud"], "result": o["result"], "winner": o["winner"],
                   "fraud_types": sorted(x[0] for x in get("fraud_type", "truth_manipulation")),
                   "truth": self.truth(get),
                   "eligible_on_truth": o["eligible_on_truth"] if "eligible_on_truth" in o.keys() else None,
                   "offer_accepted": o["offer_accepted"] if "offer_accepted" in o.keys() else None,
                   "decisive_codes": json.loads(o["decisive_codes"]), "loss_exposure_thb": o["loss_exposure_thb"]}
            row = to_round(app, [dict(v) for v in get("check_type, result, completed_at", "obs_verification")], dec, out, self.cfg)
            if o["sample_weight"] != 1:
                row["w"] = o["sample_weight"]   # แถวนี้แทนกี่รอบจริง
            rows.append(row)
            self.seq = o["seq"]
        return rows


def read_rules(path):
    """rules.json ของ duel: กฎที่ Agent เจ้าหน้าที่สร้าง เก็บเฉพาะส่วนที่หน้าเว็บใช้"""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return [{k: r.get(k) for k in ("id", "state", "text", "born", "n", "fraud", "honest", "trial")} for r in d["rules"]]


def read_points(path, keep=2000):
    """metrics.jsonl ของ duel: คะแนน reward ต่อช่วง นับทุกเคส (รุ่นก่อน 3 ไม่มีคะแนน จึงไม่มี c, o)"""
    rows = []
    with Path(path).open("rb") as fh:
        for line in fh:
            if not line.endswith(b"\n"):
                break
            m = json.loads(line)
            if ("customer_points" in m or "fraud_approved" in m) and m.get("cases"):
                rows.append({"z": m["total_cases"], "n": m["cases"], "fraud": m["fraud"],
                             **({"c": round(m["customer_points"], 2), "o": round(m["officer_points"], 2)} if "customer_points" in m else {}),
                             # ผ่านอนุมัติ, ผิดเกณฑ์สินเชื่อทั่วไป, สุจริตที่ควรผ่าน, สุจริตที่ถูกสงสัยผิด
                             **{a: m[b] for a, b in (("k", "fraud_approved"), ("pol", "fraud_policy_reject"),
                                                     ("he", "honest_eligible"), ("fa", "false_alarm"),
                                                     # ทุจริตที่ผ่านและได้เงินเกินสิทธิ์, ผลสอบ (มีเฉพาะช่วงที่สอบ)
                                                     ("g", "fraud_approved_gain"), ("ex", "exam_fraud_blocked_rate"),
                                                     # สินเชื่อที่อนุมัติ, เงินปล่อยกู้, หนี้เสีย, ตั้งใจเบี้ยว, ผ่อนไม่ไหว, เงินสูญ, กำไร (ตั้งแต่รุ่น 5)
                                                     ("l", "loans"), ("len", "lent_thb"), ("d", "defaults"), ("ds", "defaults_strategic"), ("dh", "defaults_hardship"),
                                                     ("cl", "credit_loss_thb"), ("pr", "profit_thb"),
                                                     # คนที่จะจ่ายครบและคนที่จะเป็นหนี้เสีย กับจำนวนที่ถูกปฏิเสธเพราะเสี่ยงไม่ชำระหนี้
                                                     ("gp", "good_payers"), ("gpr", "good_payers_refused"), ("bp", "bad_payers"), ("bpr", "bad_payers_refused"),
                                                     # สุจริตทั้งหมด, สุจริตที่ได้กู้และผ่อนดี, ข้อเสนอวงเงินต่ำลง, ไม่รับ (ตั้งแต่รุ่น 7)
                                                     ("ho", "honest"), ("gs", "good_served"), ("om", "offers_made"), ("od", "offers_declined"),
                                                     ("ps", "pressure"), ("xb", "exam_bad_payers_found_rate")) if b in m},
                             # KPI ตั้งแต่รุ่น 6: [ชื่อ, เป้า, max หรือ min, ค่าของ 3 หน้าต่างล่าสุดรวมกัน], เจ้าหน้าที่เตือนตัวเองหรือไม่
                             **({"kp": [[k["name"], k["target"], k["direction"], k["value"]] for k in m["kpi"]], "al": bool((m.get("officer_view") or {}).get("alert"))} if m.get("kpi") else {}),
                             # ใครทุจริต → [ครั้งที่ลอง, สำเร็จ, เงินเกินสิทธิ์]
                             **({"bw": {k: [v["attempts"], v["wins"], v["illicit_thb"]] for k, v in m["by_who"].items()}} if m.get("by_who") else {}),
                             **({"ph": max(m["phases"], key=m["phases"].get)} if m.get("phases") else {})})
    return rows[-keep:]


def read_exams(path):
    """evaluation.json ของ duel: ผลสอบเฉลี่ยทุกชุดสุ่ม แยกตามรุ่นของเจ้าหน้าที่ (ไฟล์รุ่นเก่าไม่มีผลสอบ จะได้ list ว่าง)"""
    d, out = json.loads(Path(path).read_text(encoding="utf-8")), []
    for g in d if isinstance(d, list) else []:
        runs = [r["exam"] for r in g.get("runs") or [] if r.get("exam")]
        if runs and g.get("scenario") != "never_adapts":   # ตัวเทียบที่ปิดความสามารถไว้ ดูได้ในตาราง KPI
            out.append({"who": g["officer"], "seeds": len(runs),
                        "at": [[round(sum(e["cases"] for e in x) / len(x)), round(sum(e["exam_fraud_blocked_rate"] for e in x) / len(x), 4)]
                               for x in zip(*runs)]})
    return out


SALES = ("lent_thb_per_case", "good_customers_served_rate", "false_alarm_rate", "false_reject_rate", "customer_win_rate", "profit_thb_per_case", "good_payers_refused_rate")   # ตั้งแต่รุ่น 7
RATES = ("customer_win_rate", "fraud_share", "false_alarm_rate", "false_reject_rate", "default_rate", "strategic_rate", "default_rate_honest", "credit_loss_rate", "profit_thb_per_case")


def read_compare(path):
    """evaluation.json และ economy.json: ค่าเฉลี่ยทุกชุดสุ่มของแต่ละแถว เฉพาะไฟล์ที่วัดหนี้เสีย พร้อมค่าต่ำสุดและสูงสุดของอัตราหนี้เสีย"""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return [{"who": g["officer"], "scene": g.get("scenario"), "seeds": g["seeds"], "each": g["cases_each"],
             **{k: round(g[k], 6) for k in (*RATES, "default_rate_min", "default_rate_max", "kpi_all_met_rate", "kpi_all_met_rate_min", "kpi_all_met_rate_max",
                                      *(a + b for a in SALES for b in ("", "_min", "_max") if "lent_thb_per_case" in g)) if k in g}}
            for g in (d if isinstance(d, list) else []) if "default_rate" in g]


def history_files(root):
    """ผลที่เก็บไว้ของทุกรุ่น: agents/results/ คือรุ่น 1 และ agents/results/vN/ คือรุ่น N"""
    base = Path(root) / "agents" / "results"
    return {("v1" if p.parent == base else p.parent.name): p for p in [base / "metrics.jsonl", *base.glob("v*/metrics.jsonl")] if p.exists()}


def read_history(root, notes=None, current=None, points=40):
    """ประวัติต่อเนื่องของทุกรุ่น เรียงตามเวลาที่รัน แต่ละแถว = [ใบสมัคร, ทุจริต, ทุจริตผ่าน, สุจริตที่ควรผ่าน, สงสัยผิด หรือ null]
    current = metrics.jsonl ของการรันที่กำลังแสดง ต่อท้ายให้ถ้ายังไม่ได้เก็บเป็นรุ่น"""
    out, seen, fair = [], set(), []
    for name, p in [*history_files(root).items(), *([("now", Path(current))] if current and Path(current).exists() else [])]:
        rows = [json.loads(x) for x in p.read_bytes().splitlines(keepends=True) if x.endswith(b"\n")]
        rows = [m for m in rows if m.get("cases")]
        key = rows and (rows[0].get("at"), rows[0]["fraud"], rows[0]["fraud_approved"])
        if not rows or key in seen:
            continue
        seen.add(key)
        ev, rep, world, limit = p.with_name("evaluation.json"), p.with_name("report.html"), None, None
        if ev.exists() and isinstance(d := json.loads(ev.read_text(encoding="utf-8")), list) and d:
            world = d[-1].get("environment", "").replace("loansim-", "").replace("loansim", "v1").replace("_", ".")
            same = [g for g in d if g.get("customer") == d[-1].get("customer") and g.get("environment") == d[-1].get("environment")]
            if len(same) > 1 and name != "now":   # รุ่นก่อนกับรุ่นใหม่ที่แข่งในเงื่อนไขเดียวกันจริง ๆ
                fair.append({"in": name, "world": world, "rows": [{k: g.get(k) for k in ("officer", "seeds", "customer_win_rate", "false_alarm_rate")} for g in same[-2:]]})
        if rep.exists() and (m := re.search(r"เพดาน (\d+)%", rep.read_text(encoding="utf-8"))):
            limit = int(m[1])
        g = max(1, -(-len(rows) // points))
        st = p.with_name("status.json")   # รุ่นที่เรียนรู้ต่อจากรุ่นก่อน
        after = (json.loads(st.read_text(encoding="utf-8")).get("earlier_runs") or []) if st.exists() else []
        total = lambda c, k: sum(m[k] for m in c) if all(k in m for m in c) else None
        out.append({"id": name, "world": world, "limit": limit, "note": (notes or {}).get(name), "at": rows[0].get("at"), "after": after[-1]["run"] if after else None,
                    "rows": [[total(c, k) for k in ("cases", "fraud", "fraud_approved", "honest_eligible", "false_alarm")]
                             for c in (rows[i:i + g] for i in range(0, len(rows), g))]})
    out.sort(key=lambda r: r["at"] or "")
    fair.sort(key=lambda f: next((i for i, r in enumerate(out) if r["id"] == f["in"]), 0))
    return {"runs": out, "fair": fair}
