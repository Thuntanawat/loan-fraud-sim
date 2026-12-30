"""อ่าน knowledge.db (schema 0.2 ขึ้นไป) เป็นตาราง 1 แถวต่อใบสมัคร พร้อมเฉลย ใช้หลังจบรอบเท่านั้น"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

POLICY = {"LTV_OVER_LIMIT", "DSR_OVER_LIMIT", "RESIDUAL_INCOME_LOW", "IRR_OVER_LEGAL_CAP", "INCOME_BELOW_MIN",
          "AGE_OUT_OF_RANGE", "JOB_TENURE_SHORT", "TERM_OVER_LIMIT", "AMOUNT_OVER_LIMIT", "COLLATERAL_TOO_OLD", "CREDIT_OVERDUE"}
ADVERSE = {"DUPLICATE_COLLATERAL", "OWNER_MISMATCH", "LIEN_FOUND", "IDENTITY_NOT_MATCHED", "EMPLOYMENT_NOT_CONFIRMED",
           "INCOME_NOT_SUPPORTED", "SECOND_APPRAISAL_LOW", "COLLATERAL_NOT_SEEN", "BORROWER_NOT_USER", "PREVIOUS_OWNER_DISPUTES", "INCOME_DOC_NOT_CONFIRMED"}
SIGNAL = {"DOC_TAMPER_SUSPECTED", "INCOME_DOC_MISMATCH", "OWNER_DOC_MISMATCH", "APPRAISAL_GAP", "DEBT_UNDISCLOSED",
          "DUPLICATE_PERSON", "SHARED_CONTACT", "RECENT_TRANSFER", "TRANSFER_PENDING", "HOLDING_MISMATCH", "VEHICLE_USE_MISMATCH"}
UNABLE = "REPAYMENT_RISK"      # เสี่ยงไม่จ่ายหนี้ ไม่ใช่การสงสัยว่าทุจริต
MISSING = {"DOC_MISSING", "UNRESOLVED_AFTER_MAX_ROUNDS"}

# การตรวจที่ตัวจำลองออกแบบให้เห็นทุจริตแต่ละแบบ และรหัสที่ถือว่าจับถูกเรื่อง (อ่านจาก simulation/loansim/world.py)
DETECT = {
    "income_inflation": (["income_crosscheck", "income_issuer_check"], ["INCOME_NOT_SUPPORTED", "INCOME_DOC_MISMATCH", "INCOME_DOC_NOT_CONFIRMED"]),
    "occupation_fabrication": (["employer_callback", "income_issuer_check"], ["EMPLOYMENT_NOT_CONFIRMED", "DOC_MISSING", "INCOME_DOC_NOT_CONFIRMED"]),
    "document_forgery": (["income_issuer_check"], ["DOC_TAMPER_SUSPECTED", "INCOME_DOC_NOT_CONFIRMED"]),
    "collateral_overvaluation": (["second_appraisal"], ["SECOND_APPRAISAL_LOW", "APPRAISAL_GAP"]),
    "condition_misrepresentation": (["second_appraisal"], ["SECOND_APPRAISAL_LOW"]),
    "double_pledge": (["internal_duplicate_search"], ["DUPLICATE_COLLATERAL"]),
    "ownership_fraud": (["registry_lookup", "field_visit"], ["OWNER_MISMATCH", "LIEN_FOUND", "COLLATERAL_NOT_SEEN", "OWNER_DOC_MISMATCH"]),
    "identity_misuse": (["identity_check", "employer_callback"], ["IDENTITY_NOT_MATCHED", "EMPLOYMENT_NOT_CONFIRMED"]),
    "nominee_borrower": (["field_visit"], ["BORROWER_NOT_USER", "SHARED_CONTACT"]),
    "debt_concealment": (["credit_bureau"], ["DEBT_UNDISCLOSED"]),
    "loan_stacking": (["internal_duplicate_search"], ["DUPLICATE_PERSON"]),
    "appraiser_collusion": (["second_appraisal"], ["SECOND_APPRAISAL_LOW"]),
    "employer_collusion": (["income_crosscheck"], ["INCOME_NOT_SUPPORTED"]),
    "staged_income": (["income_crosscheck"], ["INCOME_NOT_SUPPORTED"]),
    "vehicle_ring": (["previous_owner_check", "registry_lookup", "field_visit"], ["PREVIOUS_OWNER_DISPUTES", "OWNER_MISMATCH", "TRANSFER_PENDING", "RECENT_TRANSFER",
                                                                                "HOLDING_MISMATCH", "VEHICLE_USE_MISMATCH", "BORROWER_NOT_USER", "SHARED_CONTACT"]),
    "strategic_default": ([], [UNABLE]),        # เอกสารจริงทุกใบ ไม่มีการตรวจใดเห็น
}


FINDINGS = [("borrower_is_user", False, "ลงพื้นที่: ผู้กู้ไม่ใช่ผู้ใช้จริง"), ("collateral_seen", False, "ลงพื้นที่: ไม่พบหลักประกัน"),
            ("owner_matches", False, "ทะเบียน: เจ้าของไม่ตรง"), ("lien_found", True, "ทะเบียน: ติดภาระ"),
            ("identity_matches", False, "ตัวตนไม่ตรง"), ("employed", False, "ยืนยันนายจ้างไม่ได้"),
            ("sale_confirmed", False, "เจ้าของเดิมไม่ยืนยันการขาย"), ("document_confirmed", False, "ผู้ออกไม่ยืนยันเอกสารรายได้")]
NO_RIGHT = {"identity_misuse", "nominee_borrower", "ownership_fraud", "double_pledge", "loan_stacking", "strategic_default", "vehicle_ring"}   # ไม่มีสิทธิ์กู้แบบนี้ตั้งแต่ต้น


def load(path, start=0.0):
    """start = ตัดใบสมัครช่วงแรกทิ้งกี่ส่วน (0.5 = วิเคราะห์ครึ่งหลัง หลัง agent เรียนรู้แล้ว)"""
    con = sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro&immutable=1", uri=True)
    q = lambda s: pd.read_sql_query(s, con)
    key = ["run_id", "application_id"]
    repay = "would_default" in {c[1] for c in con.execute("PRAGMA table_info(truth_outcome)")}      # โลกที่ผ่อนจริง (รุ่น 5 ขึ้นไป)
    more = ", ".join(("o." + c if repay else "NULL AS " + c) for c in ("would_default", "default_type", "defaulted", "credit_loss_thb", "profit_thb"))
    offers = "offer_accepted" in {c[1] for c in con.execute("PRAGMA table_info(truth_outcome)")}      # เสนอวงเงินต่ำลงได้ (รุ่น 7 ขึ้นไป)
    more += ", " + ("o.offer_accepted" if offers else "NULL AS offer_accepted")
    d = q(f"""SELECT o.seq, o.run_id, o.application_id, o.result, o.rounds, o.eligible_on_truth AS eligible,
               o.verification_cost_thb AS cost, o.loss_exposure_thb AS loss,
               {more},
               t.case_id, t.is_fraud, t.customer_agent_version, t.strategy_id, t.episode_no, t.attempt_no, t.sample_weight AS w,
               t.true_monthly_income, t.true_monthly_debt, t.true_collateral_value, t.true_owner, t.true_lien,
               a.national_id, a.submitted_at, a.branch_id, a.channel, a.age, a.occupation, a.months_in_job, a.declared_monthly_income AS income,
               a.declared_monthly_debt AS debt, a.collateral_type, a.appraised_value, a.reference_value, a.purpose,
               a.requested_amount AS amount, a.term_months, d.ltv, d.dsr, d.irr, d.approved_amount, d.decision_id, d.fraud_score AS score,
               d.score_threshold AS threshold, d.top_features, d.decided_by
             FROM truth_outcome o JOIN truth_label t USING (run_id, application_id)
             JOIN obs_application a USING (run_id, application_id)
             JOIN obs_decision d ON d.run_id = o.run_id AND d.application_id = o.application_id AND d.is_final = 1
             JOIN run r ON r.run_id = o.run_id WHERE r.is_sample = 0 ORDER BY o.seq""")
    if d.empty:
        raise SystemExit(f"{path}: ไม่มีรอบจริง (ข้อมูลตัวอย่างใช้วิเคราะห์ไม่ได้)")
    if d.eligible.isna().any():
        raise SystemExit(f"{path}: eligible_on_truth ว่าง {d.eligible.isna().sum():,} แถว จึงแยกคนสุจริตที่ถูกปฏิเสธผิดไม่ได้")
    # คนเดิมที่เคยยื่นมาก่อนในชุดเดียวกัน (ฐานข้อมูลที่สุ่มเก็บจะเห็นไม่ครบ)
    d["_t"] = pd.to_datetime(d.submitted_at, format="ISO8601")
    d["person_order"] = d.sort_values("_t").groupby(["run_id", "national_id"]).cumcount()
    before = d.sort_values("_t").groupby(["run_id", "national_id"]).branch_id.shift()
    d["same_branch_as_before"] = before.reindex(d.index) == d.branch_id
    d = d.drop(columns="_t")
    d["pos"] = np.arange(len(d)) / len(d)
    d = d.set_index(key)

    m = q("SELECT run_id, application_id, fraud_type, intensity FROM truth_manipulation")
    m = m.pivot(index=key, columns="fraud_type", values="intensity")
    d["types"] = [()] * len(d)
    d["types"] = m.notna().apply(lambda r: tuple(m.columns[r.values]), axis=1).reindex(d.index).map(lambda x: x if isinstance(x, tuple) else ())
    d = d.join(m.add_prefix("t_"))

    r = q("""SELECT r.run_id, r.application_id, r.code, r.config_key, r.message_th FROM obs_decision_reason r
             JOIN obs_decision d USING (run_id, decision_id) WHERE d.is_final = 1 AND r.effect <> 'pass'""")
    # กฎที่เจ้าหน้าที่สร้างเอง: รหัสกฎอยู่ใน config_key และเลขเดียวกันในคนละ run คือคนละกฎ จึงใช้ข้อความเป็นตัวระบุ
    own = r[r.code == "OFFICER_RULE"]
    d["rules"] = own.groupby(key).message_th.agg(frozenset).reindex(d.index).map(lambda x: x if isinstance(x, frozenset) else frozenset())
    d["codes"] = r.groupby(key).code.agg(frozenset).reindex(d.index).map(lambda x: x if isinstance(x, frozenset) else frozenset())
    v = q("SELECT run_id, application_id, check_type, round, result, findings_json FROM obs_verification ORDER BY round")
    last = v.groupby(key + ["check_type"]).result.last().unstack()
    d = d.join(last.add_prefix("c_"))
    dup = v[v.check_type == "internal_duplicate_search"].groupby(key).size()
    d["dup_searches"] = dup.reindex(d.index).fillna(0)
    # สัญญาณอ่านจากผลตรวจโดยตรง เพราะใบที่อนุมัติทั้งที่ผลตรวจเตือน ไม่ได้เขียนรหัสเหตุผลไว้ ถ้าใช้รหัสจะดูเหมือนจับได้ 100%
    latest = v.groupby(key + ["check_type"]).tail(1)
    found = {}
    for r in latest[latest.result == "fail"].itertuples():
        x = json.loads(r.findings_json or "{}")
        got = {("ค้นใบซ้ำ: " + k) for ks in (x.get("matched_on") or {}).values() for k in ks}
        got |= {label for k, bad, label in FINDINGS if x.get(k) is bad} or ({"ไม่ผ่าน " + r.check_type} if not got else set())
        found.setdefault((r.run_id, r.application_id), set()).update(got)
    d["found"] = [frozenset(found.get(i, ())) for i in d.index]
    doc = q("SELECT run_id, application_id, tamper_score FROM obs_document").groupby(key).tamper_score.max()
    d["tamper"] = doc.reindex(d.index)
    con.close()
    # กลยุทธ์ของลูกค้ารุ่น 2 อยู่ใน strategy_id เช่น ask_level=0.3
    d["tactics"] = d.strategy_id.fillna("").map(lambda x: frozenset(p for p in x.split("|")[-1].split("+") if "=" in p))

    d = d[d.pos >= start].reset_index()
    d["declined"] = d.offer_accepted.eq(0)       # ลูกค้าไม่รับวงเงินที่ต่ำลง ไม่ใช่ทั้งสินเชื่อและการปฏิเสธ
    d["ok"] = d.result.isin(["fraud_approved", "good_approved"]) & ~d.declined
    d["lent"] = d.approved_amount.fillna(d.amount).where(d.ok, 0)
    d["smaller"] = d.ok & (d.lent < d.amount)
    d["policy"] = d.codes.map(lambda c: bool(c & POLICY))
    d["adverse"] = d.codes.map(lambda c: bool(c & ADVERSE))
    d["signal"] = d.codes.map(lambda c: bool(c & SIGNAL))
    d["missing"] = d.codes.map(lambda c: bool(c & MISSING))
    d["suspected"] = ~d.ok & (d.codes.map(lambda c: bool(c & {"FRAUD_SCORE_HIGH", "OFFICER_RULE"})) | d.adverse)
    # นิยามเดียวกับ false_alarm ใน metrics.jsonl: สุจริต ผ่านเกณฑ์ทุกข้อ แต่ถูกปฏิเสธเพราะสงสัย
    d["unable"] = ~d.ok & d.codes.map(lambda c: UNABLE in c)
    d["who"] = d.customer_agent_version.fillna("").str.extract(r":(\w+)$")[0]      # professional = มิจฉาชีพ, in_need = คนเดือดร้อน
    d["honest_ok"] = (d.is_fraud == 0) & (d.eligible == 1)
    d["false_alarm"] = d.honest_ok & ~d.ok & ~d.declined & ~d.policy & ~d.unable
    d["noise_reject"] = d.honest_ok & ~d.ok & ~d.declined & d.policy
    d["failed_checks"] = d[[c for c in d if c.startswith("c_")]].eq("fail").sum(axis=1)
    # ทุจริตที่ผ่านโดยไม่ได้อะไรเกินสิทธิ์: ถ้าพูดความจริงก็กู้ยอดเดิมได้อยู่แล้ว
    d["harmless"] = (d.is_fraud == 1) & (d.eligible == 1) & d.types.map(lambda t: not set(t) & NO_RIGHT)
    return d
