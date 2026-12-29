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
