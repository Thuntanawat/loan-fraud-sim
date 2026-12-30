def installment(principal, annual_rate, months):
    """ค่างวดแบบลดต้นลดดอก"""
    r = annual_rate / 12
    if r == 0:
        return principal / months
    return principal * r / (1 - (1 + r) ** -months)


def irr(net_received, monthly_payment, months):
    """IRR ต่อเดือน x 12 (nominal) ฐานเดียวกับเพดานดอกเบี้ยแบบลดต้นลดดอก"""
    if monthly_payment * months <= net_received:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        pv = monthly_payment * (1 - (1 + mid) ** -months) / mid
        if pv > net_received:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2 * 12


def loan_terms(application, amount, first_amount=None, release_after=None):
    """เงื่อนไขกู้ของวงเงินใหม่ คงดอกเบี้ย ระยะผ่อน และอัตราค่าธรรมเนียมเดิม ใช้แทน application["loan"] ได้

    first_amount + release_after = แบ่งจ่าย: งวดที่สองจ่ายเมื่อผ่อนตรงเวลาครบ release_after งวดแรก แล้วคิดค่างวดใหม่จากยอดคงเหลือ
    """
    old = application["loan"]
    rate, term = old["annual_rate"], old["term_months"]
    if not 0 < amount <= old["requested_amount"]:
        raise ValueError("amount ต้องมากกว่า 0 และไม่เกินวงเงินที่ขอ")
    if (first_amount is None) != (release_after is None):
        raise ValueError("แบ่งจ่ายต้องระบุทั้ง first_amount และ release_after")
    loan = {**old, "requested_amount": amount, "monthly_installment": round(installment(amount, rate, term)),
            "upfront_fees": round(old["upfront_fees"] * amount / old["requested_amount"])}
    if amount == old["requested_amount"]:
        loan["monthly_installment"] = old["monthly_installment"]
    if first_amount is not None:
        if not 0 < first_amount < amount or not 1 <= release_after < term:
            raise ValueError("first_amount ต้องน้อยกว่า amount และ release_after ต้องอยู่ในระยะผ่อน")
        pay1, balance = round(installment(first_amount, rate, term)), first_amount
        for _ in range(release_after):
            balance = balance * (1 + rate / 12) - pay1
        loan["disbursement"] = {
            "first_amount": first_amount, "second_amount": amount - first_amount, "release_after": release_after,
            "first_installment": pay1,
            "second_installment": round(installment(balance + amount - first_amount, rate, term - release_after))}
    return loan
