"""แยกรายละเอียดของใบทุจริต: อะไรเท็จ เท็จแบบไหน ตรวจพบได้ด้วยอะไร และการตรวจนั้นได้ผลหรือไม่

อยู่ในระดับการจำแนกเคสของทีมป้องกันทุจริต ไม่มีวิธีทำเอกสารปลอม
เป็นฟังก์ชันล้วนจากใบสมัคร เฉลย และผลตรวจ จึงใช้กับข้อมูลที่รันไปแล้วได้ ผลลัพธ์เป็นเฉลย ห้ามให้เจ้าหน้าที่เห็น
"""
from math import log

from .policy import INCOME_DOCS, assess, latest_checks

ITEMS = {
    "salary_slip": "สลิปเงินเดือน", "bank_statement": "รายการเดินบัญชี", "income_certificate": "หนังสือรับรองรายได้",
    "national_id_card": "บัตรประชาชน", "vehicle_registration": "เล่มทะเบียนรถ", "title_deed": "โฉนดที่ดิน",
    "appraisal_report": "รายงานประเมินราคา", "employer_confirmation": "คำยืนยันจากนายจ้าง",
    "income_statement": "รายได้ที่แจ้ง", "occupation_statement": "อาชีพที่แจ้ง", "ownership_statement": "ความเป็นเจ้าของที่แจ้ง",
    "lien_statement": "ภาระผูกพันที่แจ้ง", "debt_statement": "หนี้ที่แจ้ง", "condition_statement": "สภาพหลักประกันที่แจ้ง",
    "other_applications": "ใบสมัครที่สาขาอื่น", "borrower_role": "ผู้กู้ตัวจริง", "repayment_intent": "ความตั้งใจผ่อน",
    "vehicle_source": "ที่มาของรถที่แจ้ง",
}
DOCUMENT_ITEMS = ("salary_slip", "bank_statement", "income_certificate", "national_id_card", "vehicle_registration",
                  "title_deed", "appraisal_report", "employer_confirmation")
METHODS = {
    "figures_altered": "ตัวเลขถูกแก้ให้สูงกว่าจริง",
    "content_fabricated": "เอกสารถูกทำขึ้นเอง แม้ตัวเลขตรงความจริง",
    "issuer_did_not_issue": "อ้างนายจ้างที่ไม่ได้จ้างและไม่ได้ออกเอกสารให้",
    "owner_altered": "ชื่อเจ้าของถูกเปลี่ยนเป็นผู้กู้",
    "lien_hidden": "ลบภาระผูกพันออกจากเอกสาร",
    "belongs_to_other": "เป็นของบุคคลอื่น",
    "genuine_by_collusion": "ออกโดยผู้ออกตัวจริงที่ร่วมมือ แต่เนื้อหาเท็จ",
    "genuine_but_staged": "เอกสารจริง แต่รายได้ในช่วงนั้นถูกสร้างไว้ล่วงหน้า",
    "value_inflated": "ราคาสูงเกินจริง",
    "false_statement": "แจ้งไม่ตรงความจริง และเอกสารไม่ได้สนับสนุน",
    "omission": "ไม่แจ้งข้อมูลที่ต้องแจ้ง",
    "condition_hidden": "ปิดบังความเสียหายหรือสภาพจริง",
    "same_collateral_reused": "ใช้หลักประกันชิ้นเดียวกันหลายสาขา",
    "parallel_loans": "กู้หลายสาขาพร้อมกันด้วยหลักประกันคนละชิ้น",
    "acting_for_other": "กู้แทนบุคคลอื่น",
    "supplied_by_ring": "รถเป็นของคนอื่น ขบวนการจัดหามาให้ใช้จำนำ",
    "sham_transfer": "เอกสารจริง แต่เป็นการโอนชื่อชั่วคราวเพื่อใช้กู้",
    "no_intent_to_repay": "ตั้งใจจ่ายไม่กี่งวดแล้วทิ้งหนี้",
}
ISSUER_CAN_DENY = ("figures_altered", "content_fabricated", "issuer_did_not_issue")
DETECTION = {
    "caught": "ตรวจแล้วพบ", "missed": "ตรวจแล้วไม่พบ", "inconclusive": "ตรวจแล้วสรุปไม่ได้", "not_run": "ไม่ได้ตรวจ",
}
GAPS = {
    "found": "มีสัญญาณหรือผลตรวจที่พบแล้ว", "checked_but_missed": "ตรวจแล้วแต่ไม่พบ",
    "not_checked": "ไม่ได้สั่งตรวจสิ่งที่จะพบ", "no_direct_check": "ไม่มีการตรวจที่พบได้โดยตรง",
}

# ผลตรวจข้อไหนที่ชี้เรื่องนั้นโดยตรง; อื่น ๆ ใช้ result == "fail"
FINDING = {
    ("registry_lookup", "ownership_statement"): ("owner_matches", False),
    ("registry_lookup", "vehicle_registration"): ("owner_matches", False),
    ("registry_lookup", "title_deed"): ("owner_matches", False),
    # เอกสารสิทธิ์ที่ลบภาระผูกพันแยกตรวจใน add()
    ("registry_lookup", "lien_statement"): ("lien_found", True),
    ("field_visit", "ownership_statement"): ("collateral_seen", False),
    ("field_visit", "vehicle_registration"): ("collateral_seen", False),
    ("field_visit", "title_deed"): ("collateral_seen", False),
    ("registry_lookup", "vehicle_source"): ("owner_matches", False),
    ("field_visit", "vehicle_source"): ("vehicle_use_matches", False),
    ("field_visit", "borrower_role"): ("borrower_is_user", False),
}


def describe_falsification(application, truth, verifications, cfg, documents_added=()):
    """คืนรายการสิ่งที่เท็จของใบทุจริต 1 ใบ (ใบสุจริตได้ list ว่าง)

    ก่อน v4 แผน document_forgery ที่ไม่มีเรื่องเท็จอื่นให้ปลอมอาจไม่มีเอกสารใดเปลี่ยนจริง ตั้งแต่ v4 ทุกแผนระบุเอกสารเสมอ
    """
    if not truth["is_fraud"]:
        return []
    app = {**application, "documents": [*application["documents"], *documents_added]}
    person, col = app["applicant"], app["collateral"]
    types, docs = set(truth["fraud_types"]), {d["doc_type"]: d for d in app["documents"]}
    checks = latest_checks(verifications)
    raised = {r["code"] for r in assess(app, verifications, cfg)["signals"]}
    out = []
    exact = truth.get("true_altered_documents")          # มีใน profile v4: รู้แน่ว่าฉบับไหน ไม่ต้องอนุมาน
    altered = {d["doc_type"]: d["method"] for d in exact or ()}
    original = {d["doc_type"] for d in application["documents"]}

    def add(item, method, fraud_type, by_checks=(), by_signals=(), declared=None, actual=None, certain=True):
        detection = {}
        if "income_issuer_check" in cfg["checks"] and item in INCOME_DOCS and method in ISSUER_CAN_DENY:   # v6
            by_checks = [*by_checks, "income_issuer_check"]
        for check in by_checks:
            v = checks.get(check)
            if v is None:
                detection[check] = "not_run"
            elif v["result"] == "inconclusive":
                detection[check] = "inconclusive"
            else:
                if check == "internal_duplicate_search":
                    kind = "collateral" if method == "same_collateral_reused" else "person"
                    hit = any(kind in kinds for kinds in v["findings"]["matched_on"].values())
                elif check == "credit_bureau":
                    hit = "DEBT_UNDISCLOSED" in raised
                elif method == "lien_hidden":
                    hit = v["findings"]["lien_found"]
                elif (check, item) in FINDING:
                    key, bad = FINDING[(check, item)]
                    hit = v["findings"][key] is bad
                else:
                    hit = v["result"] == "fail"
                detection[check] = "caught" if hit else "missed"
        signals = {code: code in raised for code in by_signals}
        states = set(detection.values())
        if "caught" in states or any(signals.values()):
            gap = "found"
        elif "not_run" in states:
            gap = "not_checked"
        elif states:
            gap = "checked_but_missed"
        else:
            gap = "no_direct_check"
        out.append({"item": item, "is_document": item in DOCUMENT_ITEMS, "method": method, "fraud_type": fraud_type,
                    "declared": declared, "actual": actual, "certain": certain, "detection": detection,
                    "signals": signals, "gap": gap, "summary_th": f"{ITEMS[item]}: {METHODS[method]}"})

    # ---------- รายได้และอาชีพ ----------
    declared, true = person["declared_monthly_income"], truth["true_monthly_income"]
    incomes = {t: docs[t]["fields"]["monthly_income"] for t in INCOME_DOCS if t in docs}
    inflated = [t for t in ("employer_collusion", "staged_income", "income_inflation") if t in types]
    tamper = ("DOC_TAMPER_SUSPECTED",)
    fake_job = "occupation_fabrication" in types and "employer_collusion" not in types
    if "employer_collusion" in types:
        for t, amount in incomes.items():
            add(t, "genuine_but_staged" if t == "bank_statement" else "genuine_by_collusion", "employer_collusion", ["income_crosscheck"], (), amount, true)
        add("employer_confirmation", "genuine_by_collusion", "employer_collusion", ["income_crosscheck"], (),
            person["occupation"], truth["true_occupation"])
    elif "staged_income" in types:
        for t, amount in incomes.items():
            add(t, "genuine_but_staged", "staged_income", ["income_crosscheck"], (), amount, true)
        if not incomes:
            add("income_statement", "false_statement", "staged_income", ["income_crosscheck"], (), declared, true)
    elif inflated or fake_job:
        gap = abs(log(declared / true))
        changed = False
        for t, amount in incomes.items():
            # เอกสารที่ถูกแก้จะใกล้ตัวเลขที่แจ้ง เอกสารที่ไม่ถูกแก้จะใกล้รายได้จริง
            near_declared = abs(log(amount / declared)) < abs(log(amount / true))
            known = exact is not None and t in original
            if known:
                near_declared = t in altered
            if fake_job and t == "salary_slip":
                add(t, "issuer_did_not_issue", "occupation_fabrication", ["employer_callback", "income_crosscheck"], tamper,
                    amount, true)
            elif inflated and "document_forgery" in types and near_declared and altered.get(t) != "content_fabricated":
                changed = True
                add(t, "figures_altered", "document_forgery", ["income_crosscheck"], tamper, amount, true, known or gap > 0.25)
        if inflated and not changed:
            add("income_statement", "false_statement", "income_inflation", ["income_crosscheck"], ["INCOME_DOC_MISMATCH"],
                declared, true)
    elif exact is None and types == {"document_forgery"} and cfg["world"].get("forgery_always_traces"):
        for t, amount in incomes.items():   # ข้อมูลไม่บอกว่าฉบับไหน จึงไม่แน่นอน
            add(t, "content_fabricated", "document_forgery", (), tamper, amount, true, False)
    for t, method in altered.items():
        if method == "content_fabricated":
            add(t, method, "document_forgery", (), tamper, incomes.get(t), true)
    if fake_job:
        add("occupation_statement", "false_statement", "occupation_fabrication", ["employer_callback"], ["DOC_MISSING"],
            person["occupation"], truth["true_occupation"])

    # ---------- ตัวตนและผู้กู้ ----------
    if "identity_misuse" in types:
        add("national_id_card", "belongs_to_other", "identity_misuse", ["identity_check", "employer_callback"], tamper)
    if "nominee_borrower" in types:
        add("borrower_role", "acting_for_other", "nominee_borrower", ["field_visit"], ["SHARED_CONTACT"])

    # ---------- หลักประกัน ----------
    value, real = col["appraisal"]["appraised_value"], truth["true_collateral_value"]
    if "vehicle_ring" in types:
        add("vehicle_source", "supplied_by_ring", "vehicle_ring", ["registry_lookup", "previous_owner_check", "field_visit"],
            ["RECENT_TRANSFER", "TRANSFER_PENDING", "HOLDING_MISMATCH", "SHARED_CONTACT"])
        if altered.get("vehicle_registration") == "owner_altered":
            add("vehicle_registration", "owner_altered", "document_forgery", ["registry_lookup"], tamper)
        elif truth["true_transfer_status"] == "registered" and "vehicle_registration" in docs:
            add("vehicle_registration", "sham_transfer", "vehicle_ring", ["previous_owner_check"], ["RECENT_TRANSFER"])
    elif not truth["true_owner"]:
        title = next((t for t in ("vehicle_registration", "title_deed") if t in docs), None)
        same_name = title and docs[title]["fields"]["owner_national_id"] == person["national_id"]
        checks_owner = ["registry_lookup", "field_visit"]
        if same_name:
            add(title, "owner_altered", "ownership_fraud", checks_owner, tamper)
        else:
            add("ownership_statement", "false_statement", "ownership_fraud", checks_owner, ["OWNER_DOC_MISMATCH"])
    if truth["true_lien"]:
        title = next((t for t, m in altered.items() if m == "lien_hidden"), None)
        if title:
            add(title, "lien_hidden", "ownership_fraud", ["registry_lookup"], tamper)
        else:
            add("lien_statement", "omission", "ownership_fraud", ["registry_lookup"])
    if "appraiser_collusion" in types:
        add("appraisal_report", "genuine_by_collusion", "appraiser_collusion", ["second_appraisal"], ["APPRAISAL_GAP"], value, real)
    if "collateral_overvaluation" in types:
        add("appraisal_report", "value_inflated", "collateral_overvaluation", ["second_appraisal"], ["APPRAISAL_GAP"], value, real)
    if "condition_misrepresentation" in types:
        add("condition_statement", "condition_hidden", "condition_misrepresentation", ["second_appraisal"], (), value, real)

    # ---------- สิ่งที่ไม่แจ้งและเจตนา ----------
    if "debt_concealment" in types:
        add("debt_statement", "omission", "debt_concealment", ["credit_bureau"], ["DEBT_UNDISCLOSED"],
            person["declared_monthly_debt"], truth["true_monthly_debt"])
    if "double_pledge" in types:
        add("other_applications", "same_collateral_reused", "double_pledge", ["internal_duplicate_search"])
    if "loan_stacking" in types:
        add("other_applications", "parallel_loans", "loan_stacking", ["internal_duplicate_search"])
    if "strategic_default" in types:
        add("repayment_intent", "no_intent_to_repay", "strategic_default")
    return out
