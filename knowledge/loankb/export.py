"""Flat table for risk scoring: one row per finished round.

Column prefixes carry the leakage rule:
  id_     keys, time and grouping, not features     w_  sampling weight
  x_app_  known when the application was submitted  x_ver_  known just before the final decision
  d_      what the officer decided                  y_  hidden truth, labels only
"""
import csv
import json
import os
from datetime import datetime

CHECKS = ("credit_bureau", "internal_duplicate_search", "registry_lookup", "identity_check",
          "employer_callback", "income_crosscheck", "second_appraisal", "field_visit",
          "previous_owner_check", "income_issuer_check")
DOC_TYPES = ("national_id_card", "house_registration", "salary_slip", "bank_statement", "income_certificate",
             "business_registration", "vehicle_registration", "title_deed", "collateral_photo")
FRAUD_TYPES = ("income_inflation", "occupation_fabrication", "document_forgery", "collateral_overvaluation",
               "condition_misrepresentation", "double_pledge", "ownership_fraud", "identity_misuse",
               "nominee_borrower", "debt_concealment",
               "loan_stacking", "appraiser_collusion", "employer_collusion", "staged_income",
               "strategic_default", "vehicle_ring")
MATCH_KINDS = ("collateral", "person", "contact")
NOT_RUN = "not_run"


def as_int(value):
    return None if value is None else int(value)


def ratio(a, b):
    return round(a / b, 6) if a is not None and b else None


def monthly_irr(cash_out, installment, months):
    """Monthly rate at which the installments are worth cash_out."""
    if not cash_out or cash_out <= 0 or not installment or not months or installment * months < cash_out:
        return None
    low, high = 0.0, 1.0
    for _ in range(60):
        mid = (low + high) / 2
        value = installment * months if mid == 0 else installment * (1 - (1 + mid) ** -months) / mid
        low, high = (mid, high) if value > cash_out else (low, mid)
    return (low + high) / 2


def flat_row(con, seq_row):
    key = (seq_row["run_id"], seq_row["application_id"])
    where = " WHERE run_id = ? AND application_id = ?"
    a = con.execute("SELECT * FROM obs_application" + where, key).fetchone()
    all_docs = con.execute("SELECT * FROM obs_document" + where, key).fetchall()
    docs = [d for d in all_docs if d["received_round"] == 0]  # x_app_ must not see later documents
    final = con.execute("SELECT * FROM obs_decision" + where + " AND is_final = 1", key).fetchone()
    truth = con.execute("SELECT * FROM truth_label" + where, key).fetchone()
    kinds = {r[0] for r in con.execute("SELECT fraud_type FROM truth_manipulation" + where, key)}
    repaid = con.execute("SELECT * FROM post_repayment" + where, key).fetchone()
    cutoff = datetime.fromisoformat(final["decided_at"])
    latest = {}
    for v in con.execute("SELECT * FROM obs_verification" + where, key):
        done = datetime.fromisoformat(v["completed_at"])
        if done <= cutoff and (v["check_type"] not in latest or done >= latest[v["check_type"]][0]):
            latest[v["check_type"]] = (done, v["result"], json.loads(v["findings_json"] or "{}"))

    def finding(check, name):
        return latest[check][2].get(name) if check in latest else None

    def owner_matches():
        """None in a finished lookup means the transfer is still pending, which is not a mismatch."""
        found = latest["registry_lookup"][2] if "registry_lookup" in latest else {}
        if "owner_matches" not in found:
            return None
        return {True: "yes", False: "no", None: "pending"}[found["owner_matches"]]

    transfer_days = finding("registry_lookup", "last_transfer_days")
    submitted = datetime.fromisoformat(a["submitted_at"])
    attrs = json.loads(a["collateral_attributes"] or "{}")
    income, amount = a["declared_monthly_income"], a["requested_amount"]
    values = [v for v in (a["appraised_value"], a["reference_value"]) if v is not None]
    all_tamper = [d["tamper_score"] for d in all_docs if d["tamper_score"] is not None]
    tamper = [d["tamper_score"] for d in docs if d["tamper_score"] is not None]
    legible = [d["legibility"] for d in docs if d["legibility"] is not None]
    doc_income = [f["monthly_income"] for f in (json.loads(d["fields_json"] or "{}") for d in docs)
                  if f.get("monthly_income") is not None]
    spent = [a["declared_monthly_expenses"], a["declared_monthly_debt"], a["monthly_installment"]]
    irr = monthly_irr((amount or 0) - (a["upfront_fees"] or 0), a["monthly_installment"], a["term_months"])
    duplicates = finding("internal_duplicate_search", "matches")
    matched_on = finding("internal_duplicate_search", "matched_on")
    matched = {kind for kinds_ in (matched_on or {}).values() for kind in kinds_}
    second, estimated = finding("second_appraisal", "appraised_value"), finding("income_crosscheck", "estimated_monthly_income")
    bureau_debt = finding("credit_bureau", "monthly_debt")
    year = attrs.get("year")

    row = {
        "id_run": key[0], "id_application": key[1], "id_seq": seq_row["seq"],
        "id_is_sample": seq_row["is_sample"], "id_submitted_at": a["submitted_at"],
        "id_split_group": f"{key[0]}|{truth['case_id'] or key[1]}",
        "id_applicant": a["applicant_id"], "id_collateral": a["collateral_id"],
        "id_referrer": a["referrer_id"], "id_appraiser": a["appraiser_id"], "id_officer": a["officer_id"],
        "w_sample": truth["sample_weight"],
        "x_app_collateral_type": a["collateral_type"], "x_app_branch": a["branch_id"],
        "x_app_channel": a["channel"], "x_app_occupation": a["occupation"], "x_app_age": a["age"],
        "x_app_months_in_job": a["months_in_job"], "x_app_purpose": a["purpose"],
        "x_app_declared_income": income, "x_app_declared_debt": a["declared_monthly_debt"],
        "x_app_requested_amount": amount, "x_app_term_months": a["term_months"],
        "x_app_annual_rate": a["annual_rate"], "x_app_monthly_installment": a["monthly_installment"],
        "x_app_ltv": ratio(amount, min(values) if values else None),
        "x_app_dsr": ratio((a["declared_monthly_debt"] or 0) + (a["monthly_installment"] or 0), income),
        "x_app_irr": round(irr * 12, 6) if irr is not None else None,
        "x_app_household_size": a["household_size"], "x_app_months_at_address": a["months_at_address"],
        "x_app_declared_expenses": a["declared_monthly_expenses"],
        "x_app_cash_surplus_ratio":
            ratio(income - sum(spent), income) if income and None not in spent else None,
        "x_app_economy_phase": a["economy_phase"], "x_app_recession": a["recession"],
        "x_app_income_index": a["income_index"], "x_app_cost_index": a["cost_index"],
        "x_app_fuel_index": a["fuel_index"], "x_app_aid_per_adult": a["aid_per_adult"],
        "x_app_referral_type": a["referral_type"], "x_app_months_held": a["months_held"],
        "x_app_acquired_from": a["acquired_from"],
        "x_app_appraised_to_reference": ratio(a["appraised_value"], a["reference_value"]),
        "x_app_owner_differs": int(a["declared_owner_national_id"] != a["national_id"]),
        "x_app_declared_lien": a["declared_lien"],
        "x_app_collateral_other_province": int(a["collateral_province"] != a["applicant_province"]),
        "x_app_vehicle_age": submitted.year - year if year else None,
        "x_app_mileage_km": attrs.get("mileage_km"), "x_app_engine_hours": attrs.get("engine_hours"),
        "x_app_condition": attrs.get("condition"), "x_app_area_sqwah": attrs.get("area_sqwah"),
        "x_app_usable_area_sqm": attrs.get("usable_area_sqm"), "x_app_building_age": attrs.get("building_age"),
        "x_app_title_deed_type": attrs.get("title_deed_type"),
        "x_app_n_documents": len(docs),
        "x_app_max_tamper_score": max(tamper, default=None),
        "x_app_min_legibility": min(legible, default=None),
        "x_app_doc_holder_mismatch": sum(
            d["holder_national_id"] is not None and d["holder_national_id"] != a["national_id"] for d in docs),
        "x_app_doc_income_to_declared": ratio(min(doc_income, default=None), income),
    }
    have = {d["doc_type"] for d in docs}
    row.update({f"x_app_has_{t}": int(t in have) for t in DOC_TYPES})
    row.update({f"x_ver_{c}": latest[c][1] if c in latest else NOT_RUN for c in CHECKS})
    row.update({
        "x_ver_bureau_debt": bureau_debt,
        "x_ver_bureau_debt_minus_declared":
            bureau_debt - a["declared_monthly_debt"]
            if bureau_debt is not None and a["declared_monthly_debt"] is not None else None,
        "x_ver_worst_overdue_days": finding("credit_bureau", "worst_overdue_days"),
        "x_ver_owner_matches": owner_matches(), "x_ver_lien_found": as_int(finding("registry_lookup", "lien_found")),
        "x_ver_last_transfer_days": transfer_days,
        "x_ver_declared_holding_minus_registry_months":
            round(a["months_held"] - transfer_days / 30.44, 1)
            if a["months_held"] is not None and transfer_days is not None else None,
        "x_ver_vehicle_use_matches": as_int(finding("field_visit", "vehicle_use_matches")),
        "x_ver_recent_inquiries": finding("credit_bureau", "recent_inquiries"),
        "x_ver_n_duplicate_matches": len(duplicates) if duplicates is not None else None,
        **{f"x_ver_duplicate_on_{k}": int(k in matched) if matched_on is not None else None for k in MATCH_KINDS},
        "x_ver_n_documents_added": len(all_docs) - len(docs),
        "x_ver_max_tamper_score": max(all_tamper, default=None),
        "x_ver_declared_to_estimated_income": ratio(income, estimated),
        "x_ver_appraised_to_second": ratio(a["appraised_value"], second),
        "x_ver_ltv": final["ltv"], "x_ver_dsr": final["dsr"], "x_ver_irr": final["irr"],
        "x_ver_cash_surplus_ratio": final["cash_surplus_ratio"],
        "d_outcome": final["outcome"], "d_rounds": seq_row["rounds"], "d_officer_agent": final["decided_by"],
        "d_fraud_score": final["fraud_score"], "d_approved_amount": final["approved_amount"],
        "d_approved_to_requested": ratio(final["approved_amount"], amount),
        "d_split_payment": as_int("disbursement" in json.loads(final["approved_terms"])) if final["approved_terms"] else None,
        "d_decided_at": final["decided_at"],
        "y_is_fraud": truth["is_fraud"], "y_result": seq_row["result"],
        "y_fraud_approved": int(seq_row["result"] == "fraud_approved"),
        "y_eligible_on_truth": seq_row["eligible_on_truth"],
        **{f"y_{c}": seq_row[c] for c in ("would_default", "default_type", "defaulted", "credit_loss_thb",
                                          "kept_thb", "profit_thb")},
        "y_months_paid": repaid["months_paid"] if repaid else None,
        "y_offer_accepted": seq_row["offer_accepted"],
        "y_disbursed_thb": repaid["disbursed_thb"] if repaid else None,
        "y_second_part_released": repaid["second_part_released"] if repaid else None,
        "y_collateral_outcome": repaid["collateral_outcome"] if repaid else None,
        "y_ring_id": truth["true_ring_id"], "y_transfer_status": truth["true_transfer_status"],
        "y_repayment_known_at": repaid["known_at"] if repaid else None,
        "y_loss_exposure_thb": seq_row["loss_exposure_thb"],
        "y_strategy_id": truth["strategy_id"], "y_customer_agent": truth["customer_agent"],
        "y_customer_agent_version": truth["customer_agent_version"], "y_tactics": truth["tactics"],
    })
    false_items = con.execute("SELECT item, is_document, method FROM truth_falsification" + where + " ORDER BY position", key).fetchall()
    described = truth["n_false_items"] is not None or not truth["is_fraud"]
    row["y_n_false_documents"] = sum(f["is_document"] for f in false_items) if described else None
    row["y_false_items"] = "|".join(f"{f['item']}:{f['method']}" for f in false_items) if described else None
    row.update({f"y_type_{t}": int(t in kinds) for t in FRAUD_TYPES})
    return row


def flat_rows(db, data="real"):
    """Yield flat rows in the order rounds finished. data: real, sample or all."""
    keep = {"real": "WHERE r.is_sample = 0", "sample": "WHERE r.is_sample = 1", "all": ""}[data]
    for seq_row in db.con.execute(
            f"SELECT o.*, r.is_sample FROM truth_outcome o JOIN run r USING (run_id) {keep} ORDER BY o.seq"):
        yield flat_row(db.con, seq_row)


FALSIFICATION_COLUMNS = """run_id application_id seq result collateral_type branch_id requested_amount is_document
    item method fraud_type declared actual certain gap detection_json signals_json summary_th
    customer_agent_version sample_weight""".split()


def export_falsifications(db, target, data="real", passed_only=False):
    """One row per false document or statement. Hidden truth: for analysis, never features."""
    keep = {"real": "WHERE is_sample = 0", "sample": "WHERE is_sample = 1", "all": "WHERE 1"}[data]
    if passed_only:
        keep += " AND result = 'fraud_approved'"
    n = 0
    with open(target, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(FALSIFICATION_COLUMNS)
        for row in db.con.execute(
                f"SELECT {', '.join(FALSIFICATION_COLUMNS)} FROM v_falsification {keep} ORDER BY seq, position"):
            writer.writerow(tuple(row))
            n += 1
    return n


def export_csv(db, target, data="real", stage="decision"):
    """stage 'application' leaves out x_ver_ columns, for scoring before any check is run."""
    n, writer, part = 0, None, f"{target}.part"
    try:
        with open(part, "w", newline="", encoding="utf-8-sig") as f:  # BOM: Excel shows Thai correctly
            for row in flat_rows(db, data):
                if stage == "application":
                    row = {k: v for k, v in row.items() if not k.startswith("x_ver_")}
                if writer is None:
                    writer = csv.DictWriter(f, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                n += 1
        if n:
            os.replace(part, target)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return n
