"""หลังอนุมัติ: ผ่อนรายเดือน ผิดนัด ยึดหลักประกัน ใช้เฉลยของผู้กู้และเศรษฐกิจในเดือนนั้น"""
import random
from datetime import datetime, timedelta

from .codes import VEHICLE_TYPES

MONTH = timedelta(days=30)


def simulate(app, truth, plan, economy, cfg, seed, loan=None):
    """คืน (performance, hidden): performance เจ้าหน้าที่เห็นได้เมื่อถึง known_at, hidden คือเจตนาและกำไรขาดทุน

    ผลขึ้นกับ seed, application_id และ loan เท่านั้น เรียกซ้ำหรือสลับลำดับได้ผลเดิม
    loan = เงื่อนไขอื่นจาก finance.loan_terms (v6) รายได้ เหตุไม่คาดฝัน และเจตนาของผู้กู้ยังเหมือนเดิม จึงเทียบกันได้
    """
    c, e = cfg["repayment"], cfg["economy"]
    rng = random.Random(f"{seed}-{app['application_id']}-repay")
    loan, start = loan or app["loan"], datetime.fromisoformat(app["submitted_at"])
    occupation, ctype = truth["true_occupation"], app["collateral"]["type"]
    vehicle = ctype in VEHICLE_TYPES

    # ตั้งใจทิ้งหนี้หรือไม่ และจ่ายก่อนทิ้งกี่งวด
    leaves_after = None
    if "strategic_default" in plan:
        leaves_after = 1 + round(c["strategic_extra_months"] * (1 - plan["strategic_default"]))
    elif plan and rng.random() < max(c["walk_away"].get(t, 0) for t in plan):
        leaves_after = rng.randint(1, 3)

    split = loan.get("disbursement")
    if split and leaves_after is not None and leaves_after < split["release_after"]:
        # คนตั้งใจทิ้งหนี้บางส่วนยอมผ่อนต่อจนได้เงินงวดที่สองก่อน
        if random.Random(f"{seed}-{app['application_id']}-wait").random() < cfg["offers"]["wait_for_second"]:
            leaves_after = split["release_after"]

    first = economy.at(start)
    income0 = truth["true_monthly_income"] / economy.income_factor(occupation, first)
    expense0 = truth["true_monthly_expenses"] / first["cost"]
    savings = rng.expovariate(1 / c["savings_months_mean"]) * truth["true_monthly_income"]
    shock_left = 0
    balance, rate, pay = loan["requested_amount"], loan["annual_rate"] / 12, loan["monthly_installment"]
    disbursed, released = balance, None
    if split:
        balance, pay, released = split["first_amount"], split["first_installment"], False
        disbursed = balance
    months = min(loan["term_months"], c["horizon_months"])
    statuses, collected, missed, reason = "", 0, 0, None
    for m in range(1, months + 1):
        t = economy.at(start + m * MONTH)
        if shock_left:
            shock_left -= 1
        elif rng.random() < c["shock_hazard"]["normal"] + c["shock_hazard"]["recession"] * t["recession"]:
            shock_left = c["shock_months"]
        income = income0 * economy.income_factor(occupation, t) * (1 - e["income_shock_loss"] if shock_left else 1)
        aid = min(2, app["applicant"]["household_size"]) * t["aid_per_adult"]
        before_loan = income + aid - truth["true_monthly_debt"] - expense0 * t["cost"]
        slack = expense0 * t["cost"] * c["expense_cut_max"]      # ส่วนที่รัดเข็มขัดได้
        if leaves_after is not None and m > leaves_after:
            paid = False
            reason = "strategic"
        else:
            paid = before_loan + slack + savings >= pay
            if not paid:
                reason = "hardship"
        balance *= 1 + rate
        if paid:
            savings = max(0, savings + before_loan - pay + (slack if before_loan < pay else 0))
            balance, collected, missed = max(0, balance - pay), collected + pay, 0
        else:
            savings = max(0, savings + before_loan)
            missed += 1
        statuses += "P" if paid else "M"
        if missed == c["default_after_missed"]:
            break
        if split and m == split["release_after"] and "M" not in statuses:
            balance, pay, released = balance + split["second_amount"], split["second_installment"], True
            disbursed += split["second_amount"]
    fees = loan["upfront_fees"] if disbursed == loan["requested_amount"] else round(loan["upfront_fees"] * disbursed / loan["requested_amount"])
    if "offers" in cfg:   # v6: ผลหลังผิดนัดไม่ขึ้นกับว่าผ่อนมากี่งวด จึงเทียบระหว่างเงื่อนไขได้
        rng = random.Random(f"{seed}-{app['application_id']}-collect")
    defaulted = missed == c["default_after_missed"]

    recovered = seized = 0
    ring = "vehicle_ring" in plan
    owned = truth["true_owner"]
    if defaulted and ring and truth["true_transfer_status"] == "registered":
        owned = rng.random() < c["ring_recovery_rate"]   # โอนชื่อแล้ว บริษัทบางครั้งยึดได้ก่อนเจ้าของจริงทวงคืน
    if defaulted and owned and not truth["true_lien"]:
        gone = reason == "strategic" and vehicle and not ring and rng.random() < c["vehicle_hidden_rate"]
        if not gone:
            sale = truth["true_collateral_value"] * (1 - c["sale_cost"]["vehicle" if vehicle else "property"])
            sale *= economy.collateral_factor(vehicle, t) / economy.collateral_factor(vehicle, first)
            if vehicle:
                sale *= 1 - c["yearly_wear"] * len(statuses) / 12
            if "double_pledge" in plan:
                sale *= c["double_pledge_share"]
            recovered = round(min(balance, sale))
            seized = truth["true_collateral_value"]
    # ใบที่ยังผ่อนอยู่เมื่อครบช่วงสังเกต นับเงินต้นคงเหลือเต็มจำนวน
    end_value = recovered if defaulted else round(balance)
    performance = {
        "application_id": app["application_id"], "statuses": statuses, "months_paid": statuses.count("P"),
        "defaulted": defaulted, "default_month": len(statuses) if defaulted else None,
        "outstanding_thb": round(balance), "recovered_thb": recovered,
        "known_at": (start + len(statuses) * MONTH).isoformat(timespec="seconds"),
    }
    if "true_transfer_status" in truth:   # v5: เกิดอะไรกับหลักประกันเมื่อผิดนัด
        outcome = "sold" if seized else "claimed" if not owned or truth["true_lien"] else "missing"
        if ring and not seized and rng.random() < c["ring_missing_share"]:
            outcome = "missing"
        performance["collateral_outcome"] = outcome if defaulted else None
    if "offers" in cfg:
        performance.update(disbursed_thb=disbursed, second_part_released=released)
    hidden = {
        "default_type": reason if defaulted else None,
        "credit_loss_thb": round(balance) - recovered if defaulted else 0,
        # เงินที่ผู้กู้ได้สุทธิเมื่อผิดนัด หักมูลค่าหลักประกันที่ถูกยึด; ผ่อนปกติ = 0
        "kept_thb": round(disbursed - fees - collected - seized) if defaulted else 0,
        "profit_thb": round(collected + end_value - (disbursed - fees)),
    }
    return performance, hidden
