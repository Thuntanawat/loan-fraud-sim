"""ฝั่งเจ้าหน้าที่: คำนวณจากใบสมัครและผลตรวจสอบเท่านั้น โมดูลนี้ต้องไม่ import world"""
from .codes import MESSAGES, VEHICLE_TYPES
from .finance import irr

INCOME_DOCS = ("salary_slip", "bank_statement", "income_certificate")


def required_documents(application):
    occupation = application["applicant"]["occupation"]
    if occupation in ("salaried", "government"):
        income = ["salary_slip", "bank_statement"]
    elif occupation == "business_owner":
        income = ["business_registration", "bank_statement"]
    else:
        income = ["income_certificate"]
    title = "vehicle_registration" if application["collateral"]["type"] in VEHICLE_TYPES else "title_deed"
    return ["national_id_card", "house_registration", *income, title, "collateral_photo"]


def reason(code, effect, metric=None, value=None, threshold=None, config_key=None):
    if isinstance(value, float):
        value = round(value, 4)
    return {"code": code, "effect": effect, "message_th": MESSAGES[code], "metric": metric,
            "value": value, "threshold": threshold, "config_key": config_key}


def latest_checks(verifications):
    """ผลล่าสุดของแต่ละ check_type"""
    latest = {}
    for v in verifications:
        old = latest.get(v["check_type"])
        if old is None or v["round"] >= old["round"]:
            latest[v["check_type"]] = v
    return latest


def assess(application, verifications, cfg):
    """คืน {"metrics", "policy_failures", "signals", "adverse"} โดยไม่ตัดสินว่าทุจริตหรือไม่

    policy_failures = ไม่ผ่านเกณฑ์ปกติ, signals = ควรตรวจเพิ่ม, adverse = ผลตรวจขัดกับใบสมัคร
    """
    p, s = cfg["policy"], cfg["signals"]
    person, col, loan = application["applicant"], application["collateral"], application["loan"]
    docs, ctype = application["documents"], col["type"]
    checks = latest_checks(verifications)

    def finding(check, key, default=None):
        v = checks.get(check)
        if v is None or v["result"] == "inconclusive":
            return default
        return v["findings"].get(key, default)

    failures, signals, adverse = [], [], []

    # รายได้
    declared = person["declared_monthly_income"]
    doc_incomes = [d["fields"]["monthly_income"] for d in docs if d["doc_type"] in INCOME_DOCS]
    income = min([declared, *doc_incomes])
    if doc_incomes:
        gap = 1 - min(doc_incomes) / declared
        if gap > s["income_mismatch_max"]:
            signals.append(reason("INCOME_DOC_MISMATCH", "request_info", "income_gap", gap,
                                  s["income_mismatch_max"], "signals.income_mismatch_max"))
    estimate = finding("income_crosscheck", "estimated_monthly_income")
    if estimate is not None and checks["income_crosscheck"]["result"] == "fail":
        income = min(income, estimate)
        adverse.append(reason("INCOME_NOT_SUPPORTED", "reject", "estimated_monthly_income", estimate, declared))

    # หนี้
    bureau_debt = finding("credit_bureau", "monthly_debt", 0)
    undisclosed = (bureau_debt - person["declared_monthly_debt"]) / declared
    if undisclosed > s["debt_undisclosed_ratio"]:
        signals.append(reason("DEBT_UNDISCLOSED", "request_info", "undisclosed_debt_to_income", undisclosed,
                              s["debt_undisclosed_ratio"], "signals.debt_undisclosed_ratio"))
    total_debt = max(bureau_debt, person["declared_monthly_debt"]) + loan["monthly_installment"]

    # มูลค่าหลักประกัน
    appraised, reference = col["appraisal"]["appraised_value"], col["appraisal"]["reference_value"]
    value = min(appraised, reference * (1 + s["value_over_reference_max"]))
    gap = appraised / reference - 1
    if gap > s["appraisal_gap_max"]:
        signals.append(reason("APPRAISAL_GAP", "request_info", "appraisal_gap", gap,
                              s["appraisal_gap_max"], "signals.appraisal_gap_max"))
    second = finding("second_appraisal", "appraised_value")
    if second is not None:
        value = min(value, second)
        if checks["second_appraisal"]["result"] == "fail":
            adverse.append(reason("SECOND_APPRAISAL_LOW", "reject", "second_appraised_value", second, appraised))

    # ตัวชี้วัดและเกณฑ์ปกติ
    ltv = loan["requested_amount"] / value
    dsr = total_debt / income
    cost = irr(loan["requested_amount"] - loan["upfront_fees"], loan["monthly_installment"], loan["term_months"])
    dsr_key = "below_split" if income < p["dsr_max"]["income_split"] else "above_split"
    years = int(application["submitted_at"][:4]) - col["attributes"].get("year", int(application["submitted_at"][:4]))
    maturity_age = person["age"] + loan["term_months"] / 12
    overdue = finding("credit_bureau", "worst_overdue_days", 0)

    def limit(code, metric, actual, threshold, key, bad):
        if bad:
            failures.append(reason(code, "reject", metric, actual, threshold, "policy." + key))

    limit("LTV_OVER_LIMIT", "ltv", ltv, p["ltv_max"][ctype], f"ltv_max.{ctype}", ltv > p["ltv_max"][ctype])
    limit("DSR_OVER_LIMIT", "dsr", dsr, p["dsr_max"][dsr_key], f"dsr_max.{dsr_key}", dsr > p["dsr_max"][dsr_key])
    limit("RESIDUAL_INCOME_LOW", "residual_income", income - total_debt, p["residual_income_min"],
          "residual_income_min", income - total_debt < p["residual_income_min"])
    limit("IRR_OVER_LEGAL_CAP", "irr", cost, p["rate_cap"][ctype], f"rate_cap.{ctype}",
          cost > p["rate_cap"][ctype] + 1e-4)  # เผื่อค่างวดปัดเศษเป็นบาท
    limit("INCOME_BELOW_MIN", "verified_monthly_income", income, p["income_min"], "income_min", income < p["income_min"])
    limit("AGE_OUT_OF_RANGE", "age", person["age"], p["age_min"], "age_min", person["age"] < p["age_min"])
    limit("AGE_OUT_OF_RANGE", "age_at_maturity", maturity_age, p["age_max_at_maturity"], "age_max_at_maturity",
          maturity_age > p["age_max_at_maturity"])
    limit("JOB_TENURE_SHORT", "months_in_job", person["months_in_job"], p["job_months_min"], "job_months_min",
          person["months_in_job"] < p["job_months_min"])
    limit("TERM_OVER_LIMIT", "term_months", loan["term_months"], p["term_max"][ctype], f"term_max.{ctype}",
          loan["term_months"] > p["term_max"][ctype])
    limit("AMOUNT_OVER_LIMIT", "requested_amount", loan["requested_amount"], p["amount_max"][ctype],
          f"amount_max.{ctype}", loan["requested_amount"] > p["amount_max"][ctype])
    if ctype in VEHICLE_TYPES:
        limit("COLLATERAL_TOO_OLD", "vehicle_age", years, p["vehicle_age_max"][ctype], f"vehicle_age_max.{ctype}",
              years > p["vehicle_age_max"][ctype])
    limit("CREDIT_OVERDUE", "worst_overdue_days", overdue, p["overdue_days_max"], "overdue_days_max",
          overdue > p["overdue_days_max"])

    # เอกสาร
    missing = [t for t in required_documents(application) if t not in {d["doc_type"] for d in docs}]
    if missing:
        signals.append(reason("DOC_MISSING", "request_info", "missing_documents", ",".join(missing)))
    tamper = max(d["scan"]["tamper_score"] for d in docs)
    if tamper > s["tamper_request_info"]:
        signals.append(reason("DOC_TAMPER_SUSPECTED", "request_info", "tamper_score", tamper,
                              s["tamper_request_info"], "signals.tamper_request_info"))
    if any(d["fields"].get("owner_national_id", person["national_id"]) != person["national_id"] for d in docs):
        signals.append(reason("OWNER_DOC_MISMATCH", "request_info"))

    # ผลตรวจสอบ
    matched = finding("internal_duplicate_search", "matched_on", {})
    kinds = {k for ks in matched.values() for k in ks}
    if "collateral" in kinds:
        adverse.append(reason("DUPLICATE_COLLATERAL", "reject", "matches", len(matched)))
    elif "person" in kinds:
        signals.append(reason("DUPLICATE_PERSON", "request_info", "matches", len(matched)))
    if "contact" in kinds and "person" not in kinds:
        signals.append(reason("SHARED_CONTACT", "request_info", "matches", len(matched)))
    for check, key, bad, code in (
        ("registry_lookup", "owner_matches", False, "OWNER_MISMATCH"),
        ("registry_lookup", "lien_found", True, "LIEN_FOUND"),
        ("identity_check", "identity_matches", False, "IDENTITY_NOT_MATCHED"),
        ("employer_callback", "employed", False, "EMPLOYMENT_NOT_CONFIRMED"),
        ("field_visit", "collateral_seen", False, "COLLATERAL_NOT_SEEN"),
        ("field_visit", "borrower_is_user", False, "BORROWER_NOT_USER"),
        ("income_issuer_check", "document_confirmed", False, "INCOME_DOC_NOT_CONFIRMED"),
        ("previous_owner_check", "sale_confirmed", False, "PREVIOUS_OWNER_DISPUTES"),
    ):
        if finding(check, key) is bad:
            adverse.append(reason(code, "reject", key, bad))

    # ที่มาของรถ (v5)
    registry = checks.get("registry_lookup")
    if ctype in VEHICLE_TYPES and "holding" in col:
        moved = finding("registry_lookup", "last_transfer_days")
        if moved is not None and moved <= s["recent_transfer_days"]:
            signals.append(reason("RECENT_TRANSFER", "request_info", "last_transfer_days", moved,
                                  s["recent_transfer_days"], "signals.recent_transfer_days"))
        if registry and registry["result"] != "inconclusive" and registry["findings"]["owner_matches"] is None:
            signals.append(reason("TRANSFER_PENDING", "request_info"))
        if moved is not None and col["holding"]["months_held"] * 30 - moved > s["holding_gap_days"]:
            signals.append(reason("HOLDING_MISMATCH", "request_info", "holding_gap_days",
                                  col["holding"]["months_held"] * 30 - moved, s["holding_gap_days"], "signals.holding_gap_days"))
        if finding("field_visit", "vehicle_use_matches") is False:
            signals.append(reason("VEHICLE_USE_MISMATCH", "request_info"))

    extra = {}
    if "declared_monthly_expenses" in person:   # v3: เงินเหลือหลังค่าครองชีพและหนี้ทั้งหมด เทียบรายได้
        extra["cash_surplus_ratio"] = round((income - person["declared_monthly_expenses"] - total_debt) / income, 4)
    return {
        "metrics": {**extra, "ltv": round(ltv, 4), "dsr": round(dsr, 4), "irr": round(cost, 4),
                    "verified_monthly_income": round(income), "total_monthly_debt": round(total_debt),
                    "collateral_value_used": round(value)},
        "policy_failures": failures, "signals": signals, "adverse": adverse,
        "missing_documents": missing,
    }
