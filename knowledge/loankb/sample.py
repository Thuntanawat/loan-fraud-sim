"""Synthetic stand-in rounds in the DATA_FORMAT.md shape, for trying the DB out.

All probabilities and prices here are invented. Do not draw conclusions about fraud from this data.
"""
import random
from datetime import datetime, timedelta, timezone

BKK = timezone(timedelta(hours=7))
PRICE = {"motorcycle": 45_000, "car": 420_000, "pickup": 450_000, "truck_10w": 1_400_000,
         "farm_vehicle": 380_000, "land": 900_000, "housing": 1_800_000}
INCOME = {"salaried": 28_000, "government": 32_000, "business_owner": 48_000, "freelance": 25_000,
          "farmer": 17_000, "driver": 20_000, "daily_wage": 13_000}
# fraud type -> (check that can expose it, chance the check fails, reason code)
EXPOSED_BY = {
    "income_inflation": ("income_crosscheck", 0.7, "INCOME_MISMATCH"),
    "occupation_fabrication": ("employer_callback", 0.75, "EMPLOYMENT_NOT_CONFIRMED"),
    "document_forgery": ("identity_check", 0.35, "DOC_TAMPER_SUSPECTED"),
    "collateral_overvaluation": ("second_appraisal", 0.75, "APPRAISAL_MISMATCH"),
    "condition_misrepresentation": ("field_visit", 0.6, "COLLATERAL_CONDITION_MISMATCH"),
    "double_pledge": ("internal_duplicate_search", 0.65, "DUPLICATE_APPLICATION"),
    "ownership_fraud": ("registry_lookup", 0.8, "OWNERSHIP_NOT_CONFIRMED"),
    "identity_misuse": ("identity_check", 0.8, "IDENTITY_MISMATCH"),
    "nominee_borrower": ("field_visit", 0.4, "NOMINEE_SUSPECTED"),
    "debt_concealment": ("credit_bureau", 0.85, "UNDISCLOSED_DEBT"),
}
CODE_OF_CHECK = {check: code for check, _, code in EXPOSED_BY.values()}


def sample_cases(n, seed=7):
    rng = random.Random(seed)
    clock = datetime(2027, 1, 4, 9, 0, tzinfo=BKK)
    cases = []
    while len(cases) < n:
        clock += timedelta(minutes=rng.randint(5, 45))
        plan = sorted(rng.sample(list(EXPOSED_BY), rng.choice([1, 1, 2]))) if rng.random() < 0.5 else []
        first = _case(rng, clock, plan)
        cases.append(first)
        if "double_pledge" in plan and len(cases) < n:  # same person and collateral at another branch
            cases.append(_case(rng, clock + timedelta(minutes=30), plan, twin=first))
    return cases


def _case(rng, at, plan, twin=None):
    def new_id(prefix):
        return f"{prefix}-{rng.getrandbits(32):08x}"

    def stamp(minutes):
        return (at + timedelta(minutes=minutes)).isoformat()

    force = {kind: round(rng.uniform(0.3, 1.0), 2) for kind in plan}
    app_id = new_id("APP")
    branch = rng.choice(["BKK01", "BKK02", "CNX01", "KKC01", "NMA01"])
    if twin:
        person, collateral = dict(twin["application"]["applicant"]), dict(twin["application"]["collateral"])
        hidden = {k: v for k, v in twin["truth"].items() if k.startswith("true_") or k == "case_id"}
    else:
        occupation = rng.choice(list(INCOME))
        true_income = int(INCOME[occupation] * rng.lognormvariate(0, 0.25))
        true_debt = int(true_income * rng.uniform(0, 0.25))
        kind = rng.choice(list(PRICE))
        true_value = int(PRICE[kind] * rng.lognormvariate(0, 0.3))
        number = rng.randrange(10**6)
        nid = f"SYN-{number:010d}"
        person = {
            "applicant_id": new_id("PER"), "national_id": nid, "full_name": f"ผู้กู้จำลอง {number}",
            "age": rng.randint(21, 65), "province": "จังหวัดจำลอง 1",
            "occupation": rng.choice(["salaried", "government"]) if "occupation_fabrication" in plan else occupation,
            "employer_name": f"บริษัทจำลอง {rng.randint(1, 60)}", "months_in_job": rng.randint(2, 180),
            "declared_monthly_income": int(true_income * (1 + force.get("income_inflation", 0))),
            "declared_monthly_debt": 0 if "debt_concealment" in plan else true_debt,
            "phone_hash": new_id("ph"), "address_hash": new_id("ad"),
        }
        condition = rng.choice(["good", "fair", "poor"])
        shown = "good" if "condition_misrepresentation" in plan else condition
        if kind == "land":
            attributes = {"area_sqwah": rng.randint(50, 800), "title_deed_type": "chanote", "road_access": True}
        elif kind == "housing":
            attributes = {"area_sqwah": rng.randint(16, 120), "usable_area_sqm": rng.randint(60, 260),
                          "building_age": rng.randint(1, 35), "condition": shown, "title_deed_type": "chanote"}
        else:
            use = {"engine_hours": rng.randint(300, 9000)} if kind == "farm_vehicle" else {
                "mileage_km": rng.randint(5_000, 300_000)}
            attributes = {"year": rng.randint(2012, 2026), **use, "condition": shown}
        reference = int(true_value * rng.uniform(0.95, 1.05))
        inflate = 1 + 0.6 * force.get("collateral_overvaluation", 0)
        collateral = {
            "collateral_id": new_id("COL"), "type": kind, "registration_no": f"SYN-REG-{number:06d}",
            "province": "จังหวัดจำลอง 1", "declared_owner_national_id": nid, "declared_lien": False,
            "attributes": attributes,
            "appraisal": {"appraised_value": int(reference * inflate * rng.uniform(0.95, 1.05)),
                          "reference_value": reference, "appraiser_id": f"APR-{branch}-{rng.randint(1, 2)}",
                          "method": "branch", "appraised_at": stamp(-40)},
        }
        hidden = {
            "case_id": new_id("CASE"), "true_monthly_income": true_income, "true_occupation": occupation,
            "true_monthly_debt": true_debt, "true_collateral_value": true_value,
            "true_owner": "ownership_fraud" not in plan, "true_lien": False,
        }

    declared = person["declared_monthly_income"]
    base = min(collateral["appraisal"]["appraised_value"], collateral["appraisal"]["reference_value"] * 1.2)
    term = rng.choice([24, 36, 48, 60])
    rate = 0.22 if collateral["type"] not in ("land", "housing") else 0.14
    amount = int(min(base * rng.uniform(0.35, 0.85), declared * rng.uniform(6, 16)) // 1000 * 1000) or 1000
    monthly = rate / 12
    installment = round(amount * monthly / (1 - (1 + monthly) ** -term))
    documents = [{
        "document_id": new_id("DOC"), "doc_type": doc_type, "issuer": "ผู้ออกเอกสารจำลอง",
        "issued_date": (at - timedelta(days=rng.randint(1, 60))).date().isoformat(),
        "holder_national_id": person["national_id"],
        "fields": {"monthly_income": declared} if doc_type == "salary_slip" else {},
        "scan": {"tamper_score": round(min(1, rng.betavariate(2, 9) + 0.45 * force.get("document_forgery", 0)), 3),
                 "legibility": round(rng.uniform(0.7, 1), 3)},
    } for doc_type in ("national_id_card", "salary_slip",
                       "title_deed" if collateral["type"] in ("land", "housing") else "vehicle_registration")]
    application = {
        "schema_version": "0.1", "application_id": app_id, "submitted_at": stamp(0), "branch_id": branch,
        "officer_id": f"OFF-{branch}-1", "channel": "branch", "applicant": person, "collateral": collateral,
        "loan": {"purpose": "working_capital", "requested_amount": amount, "term_months": term,
                 "annual_rate": rate, "upfront_fees": 1500, "monthly_installment": installment},
        "documents": documents,
    }

    exposure = {}
    for kind_ in plan:
        check, chance, _ = EXPOSED_BY[kind_]
        exposure[check] = max(exposure.get(check, 0), chance * (0.5 + 0.5 * force[kind_]))
    others = [c for c in CODE_OF_CHECK if c not in ("credit_bureau", "internal_duplicate_search")]
    checks = ["credit_bureau", "internal_duplicate_search", *rng.sample(others, 3)]
    verifications = []
    for i, check in enumerate(checks):
        roll = rng.random()
        result = "fail" if roll < exposure.get(check, 0.04) else "inconclusive" if roll > 0.96 else "pass"
        failed = result == "fail"
        findings = {
            "credit_bureau": {"monthly_debt": hidden["true_monthly_debt"] if failed else person["declared_monthly_debt"],
                              "worst_overdue_days": rng.choice([0, 0, 0, 15, 40])},
            "internal_duplicate_search": {"matches": [twin["application"]["application_id"]] if failed and twin else []},
            "registry_lookup": {"owner_matches": not failed, "lien_found": False},
            "identity_check": {"identity_matches": not failed},
            "employer_callback": {"employed": not failed},
            "income_crosscheck": {"estimated_monthly_income":
                                  int((hidden["true_monthly_income"] if failed else declared) * rng.uniform(0.9, 1.1))},
            "second_appraisal": {"appraised_value": int((hidden["true_collateral_value"] if failed else
                                 collateral["appraisal"]["appraised_value"]) * rng.uniform(0.95, 1.05))},
            "field_visit": {"collateral_seen": not failed, "borrower_is_user": True},
        }[check]
        verifications.append({"verification_id": new_id("VER"), "application_id": app_id, "check_type": check,
                              "round": 1, "completed_at": stamp(60 + 10 * i), "result": result,
                              "findings": findings, "cost_thb": rng.choice([20, 50, 100, 300])})

    debt = person["declared_monthly_debt"] + installment
    value_used = min(collateral["appraisal"]["appraised_value"], collateral["appraisal"]["reference_value"])
    metrics = {"ltv": round(amount / value_used, 4), "dsr": round(debt / declared, 4), "irr": None,
               "verified_monthly_income": declared, "total_monthly_debt": debt, "collateral_value_used": value_used}
    reasons = [{"code": code, "effect": "reject", "message_th": message, "metric": metric, "value": value,
                "threshold": limit, "config_key": None}
               for code, message, metric, value, limit in (
                   ("LTV_EXCEEDED", "LTV เกินเกณฑ์", "ltv", metrics["ltv"], 0.8),
                   ("DSR_EXCEEDED", "DSR เกินเกณฑ์", "dsr", metrics["dsr"], 0.6),
                   ("DOC_TAMPER_SUSPECTED", "เอกสารมีสัญญาณถูกแก้ไข", "tamper_score",
                    max(d["scan"]["tamper_score"] for d in documents), 0.6)) if value > limit]
    seen = {r["code"] for r in reasons}
    for v in verifications:
        code = CODE_OF_CHECK[v["check_type"]]
        if v["result"] == "fail" and code not in seen:
            reasons.append({"code": code, "effect": "reject", "message_th": "ผลตรวจสอบไม่ผ่าน", "metric": None,
                            "value": None, "threshold": None, "config_key": None})
    decision = {"decision_id": new_id("DEC"), "application_id": app_id, "round": 1, "decided_at": stamp(180),
                "decided_by": "sample_rules_v0", "outcome": "reject" if reasons else "approve", "is_final": True,
                "metrics": metrics, "reasons": reasons, "requested_checks": [],
                "approved_amount": None if reasons else amount}
    truth = {"application_id": app_id, "is_fraud": bool(plan), "fraud_types": plan,
             "manipulations": [{"type": k, "intensity": force[k]} for k in plan],
             "source": "loankb.sample", "strategy_id": "+".join(plan) or None, **hidden}
    return {"application": application, "verifications": verifications, "decisions": [decision], "truth": truth}
