"""Small stand-in lender, used until (or instead of) the full simulation.

Follows DATA_FORMAT.md 0.1. All people and assets are random numbers. All limits
and probabilities here are GUESSES made to exercise the agents, not Thai rules.
"""
import math

from .env import COLLATERAL, FRAUD_TYPES, Case

OCC = {  # occupation: (median monthly income, spread, share)
    "salaried": (24000, .35, .28), "government": (30000, .3, .1),
    "business_owner": (42000, .55, .14), "freelance": (22000, .5, .12),
    "farmer": (14000, .45, .14), "driver": (18000, .35, .1), "daily_wage": (11500, .25, .12),
}
VALUE = {"motorcycle": (38000, .35), "car": (330000, .45), "pickup": (400000, .4),
         "truck_10w": (1300000, .4), "farm_vehicle": (420000, .4),
         "land": (900000, .6), "housing": (1900000, .5)}
MAX_LTV = {"motorcycle": .7, "car": .75, "pickup": .75, "truck_10w": .7,
           "farm_vehicle": .65, "land": .6, "housing": .8}
RATE = {"motorcycle": .23, "car": .19, "pickup": .19, "truck_10w": .16,
        "farm_vehicle": .18, "land": .13, "housing": .09}
TERM = {"motorcycle": 24, "car": 60, "pickup": 60, "truck_10w": 60,
        "farm_vehicle": 60, "land": 120, "housing": 240}
COST = {"credit_bureau": 30, "internal_duplicate_search": 5, "registry_lookup": 40, "identity_check": 20,
        "employer_callback": 50, "income_crosscheck": 60, "second_appraisal": 400, "field_visit": 500}
MAX_DSR = .6
MAX_IRR = .24
CODES = {"credit_bureau": "DEBT_UNDISCLOSED", "internal_duplicate_search": "DUPLICATE_COLLATERAL", "registry_lookup": "OWNER_MISMATCH",
         "identity_check": "IDENTITY_NOT_MATCHED", "employer_callback": "EMPLOYMENT_NOT_CONFIRMED",
         "income_crosscheck": "INCOME_NOT_SUPPORTED", "second_appraisal": "SECOND_APPRAISAL_LOW", "field_visit": "BORROWER_NOT_USER"}
BRANCHES = ["BKK01", "BKK02", "CNX01", "KKN01", "HDY01"]


def installment(amount, annual, months):
    r = annual / 12
    return amount * r / (1 - (1 + r) ** -months)


def irr(net, pay, months):
    lo, hi = 0.0, .1
    for _ in range(40):
        mid = (lo + hi) / 2
        pv = pay * (1 - (1 + mid) ** -months) / mid if mid else pay * months
        lo, hi = (mid, hi) if pv > net else (lo, mid)
    return lo * 12


class StandinEnv:
    name = "standin"
    costs, mandatory, max_rounds = COST, ["credit_bureau", "internal_duplicate_search", "registry_lookup"], 3
    needs_clock = True
    fraud_types, tactics = FRAUD_TYPES, {}

    def __init__(self, seed=0):
        self.seed = seed

    # ---- applications
    def _person(self, rng, ctype):
        occ = rng.choices(list(OCC), [v[2] for v in OCC.values()])[0]
        med, sd, _ = OCC[occ]
        scale = 1.6 if ctype in ("truck_10w", "land") else 2.2 if ctype == "housing" else 1
        income = med * scale * math.exp(rng.gauss(0, sd))
        debt = income * max(0, rng.gauss(.12, .1))
        m, s = VALUE[ctype]
        return occ, income, debt, m * math.exp(rng.gauss(0, s))

    def honest(self, rng):
        return self._build(rng, rng.choice(COLLATERAL), {}, None)

    def fraud(self, plan, strategy_id, rng):
        m = {x["type"]: x["intensity"] for x in plan["manipulations"]}
        return self._build(rng, plan.get("collateral_type") or rng.choice(COLLATERAL), m, strategy_id)

    def _build(self, rng, ctype, m, sid):
        occ, income, debt, value = self._person(rng, ctype)
        g = m.get
        fraud = bool(m)
        rate, term = RATE[ctype] * rng.uniform(.9, 1.05), TERM[ctype]
        shown_occ, employer = occ, f"นายจ้างจำลอง {rng.randrange(400)}"
        if g("occupation_fabrication"):
            shown_occ = rng.choice(["salaried", "government"])
        shown_income = income * (1 + 1.5 * g("income_inflation", 0)) * rng.uniform(.97, 1.03)
        shown_debt = debt * (1 - g("debt_concealment", 0)) * (1 if rng.random() < .85 else .7)
        # condition lies move the reference price; appraisal lies move the appraisal above it
        ref = value * (1 + .5 * g("condition_misrepresentation", 0)) * rng.uniform(.95, 1.05)
        appraised = ref * rng.gauss(1, .05) * (1 + .7 * g("collateral_overvaluation", 0))
        # Everyone asks for a similar share of the *shown* value; fraudsters ask near the cap.
        share = rng.uniform(.75, .99) if fraud else rng.uniform(.4, 1.02)
        want = appraised * MAX_LTV[ctype] * share
        shown_capacity = max(0, shown_income * MAX_DSR - shown_debt) / installment(1, rate, term)
        amount = min(want, shown_capacity * (rng.uniform(.7, .99) if fraud else rng.uniform(.5, 1.05)))
        amount = max(3000, int(round(amount, -2)))
        nid = f"SYN-{rng.randrange(10**10):010d}"
        owner = nid
        if g("ownership_fraud") and rng.random() < .3 + .3 * g("ownership_fraud"):
            owner = f"SYN-{rng.randrange(10**10):010d}"   # visible owner mismatch on the paper
        incdoc = {"salaried": "salary_slip", "government": "income_certificate"}.get(shown_occ, "bank_statement")
        forged = g("document_forgery", 0)
        # Without altered papers the income document still shows the real income.
        doc_income = shown_income if forged or not (g("income_inflation")) else income * rng.uniform(.95, 1.1)
        docs = []
        kinds = ["national_id_card", "house_registration", incdoc,
                 "title_deed" if ctype in ("land", "housing") else "vehicle_registration", "collateral_photo"]
        for k in kinds:
            tamper = rng.betavariate(1.6, 9)
            if forged and k == incdoc:
                tamper = min(1, tamper + (.1 + .45 * forged) * rng.uniform(.5, 1.2))
            if g("identity_misuse") and k == "national_id_card":
                tamper = min(1, tamper + .3 * rng.random())
            docs.append({"doc_type": k,
                         "issuer": employer if k == incdoc else "หน่วยงานจำลอง", "issued_date": "2026-12-01",
                         "holder_national_id": nid,
                         "fields": {"monthly_income": int(doc_income)} if k == incdoc else {},
                         "scan": {"tamper_score": round(tamper, 3), "legibility": round(rng.betavariate(14, 2), 3)}})
        coll = {"collateral_id": f"COL-{rng.getrandbits(48):012x}", "type": ctype,
                "registration_no": f"SYN-REG-{rng.randrange(10**9)}", "province": "จังหวัดจำลอง",
                "declared_owner_national_id": owner, "declared_lien": False, "attributes": {},
                "appraisal": {"appraised_value": int(appraised), "reference_value": int(ref),
                              "appraiser_id": f"APR-{rng.randrange(25)}", "method": "branch",
                              "appraised_at": "2026-12-28T09:00:00+07:00"}}
        applicant = {"applicant_id": f"PER-{rng.getrandbits(48):012x}", "national_id": nid,
                     "full_name": f"ผู้กู้จำลอง {nid[-5:]}", "age": rng.randint(21, 65),
                     "province": "จังหวัดจำลอง", "occupation": shown_occ, "employer_name": employer,
                     "months_in_job": max(1, int(rng.lognormvariate(3.4, .8) * (.5 if g("occupation_fabrication") else 1))),
                     "declared_monthly_income": int(shown_income), "declared_monthly_debt": int(shown_debt),
                     "phone_hash": f"ph-{rng.getrandbits(32):08x}", "address_hash": f"ad-{rng.getrandbits(32):08x}"}
        pay = installment(amount, rate, term)
        case_id = f"CASE-{rng.getrandbits(48):012x}"
        cases = []
        branches = rng.sample(BRANCHES, 2 if g("double_pledge") else 1)
        ids = [f"APP-{rng.getrandbits(48):012x}" for _ in branches]
        for b, aid in zip(branches, ids):
            app = {"schema_version": "0.1", "application_id": aid, "submitted_at": "2026-12-28T10:00:00+07:00",
                   "branch_id": b, "officer_id": f"OFF-{b}", "channel": "branch", "applicant": applicant,
                   "collateral": coll,
                   "loan": {"purpose": "working_capital", "requested_amount": amount, "term_months": term,
                            "annual_rate": round(rate, 4), "upfront_fees": int(amount * .005),
                            "monthly_installment": round(pay)},
                   "documents": [dict(d, document_id=f"DOC-{rng.getrandbits(48):012x}") for d in docs]}
            truth = {"application_id": aid, "case_id": case_id, "is_fraud": fraud, "fraud_types": sorted(m),
                     "manipulations": [{"type": k, "intensity": v} for k, v in m.items()],
                     "source": "customer_agent" if fraud else "generator", "strategy_id": sid,
                     "true_monthly_income": int(income), "true_occupation": occ, "true_monthly_debt": int(debt),
                     "true_collateral_value": int(value), "true_owner": not g("ownership_fraud"),
                     "true_lien": bool(g("ownership_fraud")), "_siblings": [i for i in ids if i != aid]}
            cases.append(Case(app, truth))
        return cases

    # ---- checks: noisy, so one check never settles a case alone
    def check(self, case, kind, rnd, rng):
        t, a = case.truth, case.app
        m = {x["type"] for x in t["manipulations"]}
        noise = rng.random()

        def flag(bad, tpr, fpr):
            return noise < (tpr if bad else fpr)
        res = "pass"
        if kind == "credit_bureau":
            seen = t["true_monthly_debt"] if noise < .85 else a["applicant"]["declared_monthly_debt"]
            f = {"monthly_debt": int(seen * rng.uniform(.95, 1.05)), "worst_overdue_days": 0}
            bad = f["monthly_debt"] > a["applicant"]["declared_monthly_debt"] * 1.25 + 800
        elif kind == "internal_duplicate_search":
            bad = flag("double_pledge" in m, .7, .004)
            f = {"matches": (t.get("_siblings") or [f"APP-{rng.getrandbits(48):012x}"]) if bad else []}
        elif kind == "registry_lookup":
            bad = flag("ownership_fraud" in m, .85, .02)
            f = {"owner_matches": not bad, "lien_found": bad}
        elif kind == "identity_check":
            bad = flag("identity_misuse" in m, .85, .015)
            f = {"identity_matches": not bad}
        elif kind == "employer_callback":
            bad = flag("occupation_fabrication" in m, .8, .06)
            f = {"employed": not bad}
        elif kind == "income_crosscheck":
            est = t["true_monthly_income"] * math.exp(rng.gauss(0, .1))
            f = {"estimated_monthly_income": int(est)}
            bad = est < a["applicant"]["declared_monthly_income"] * .75
        elif kind == "second_appraisal":
            v = t["true_collateral_value"] * rng.gauss(1, .06)
            f = {"appraised_value": int(v)}
            bad = v < a["collateral"]["appraisal"]["appraised_value"] * .85
        else:
            bad = flag("nominee_borrower" in m, .7, .03)
            f = {"collateral_seen": rng.random() > .01, "borrower_is_user": not bad}
        if kind not in ("credit_bureau", "income_crosscheck", "second_appraisal") and rng.random() < .05:
            res, f = "inconclusive", {}
        elif bad:
            res = "fail"
        return {"verification_id": f"VER-{rng.getrandbits(48):012x}", "application_id": a["application_id"],
                "check_type": kind, "round": rnd, "completed_at": "2026-12-28T14:00:00+07:00",
                "result": res, "findings": f, "cost_thb": COST[kind]}

    # ---- ordinary lending rules, no fraud judgement
    def assess(self, app, vers):
        p, loan, ap = app["applicant"], app["loan"], app["collateral"]["appraisal"]
        income, debt = p["declared_monthly_income"], p["declared_monthly_debt"]
        for d in app["documents"]:
            if "monthly_income" in d["fields"]:
                income = min(income, d["fields"]["monthly_income"])
        value = min(ap["appraised_value"], ap["reference_value"] * 1.1)
        for v in vers:
            f = v["findings"]
            debt = max(debt, f.get("monthly_debt", 0))
            if v["result"] == "fail":
                income = min(income, f.get("estimated_monthly_income", income))
                value = min(value, f.get("appraised_value", value))
        total = debt + loan["monthly_installment"]
        mt = {"ltv": round(loan["requested_amount"] / max(value, 1), 4), "dsr": round(total / max(income, 1), 4),
              "irr": round(irr(loan["requested_amount"] - loan["upfront_fees"], loan["monthly_installment"], loan["term_months"]), 4),
              "verified_monthly_income": int(income), "total_monthly_debt": int(total), "collateral_value_used": int(value)}
        def reason(code, effect, metric=None, value=None, threshold=None, key=None):
            return {"code": code, "effect": effect, "message_th": code, "metric": metric, "value": value,
                    "threshold": threshold, "config_key": key}
        fails = [reason(f"{n.upper()}_OVER_LIMIT", "reject", n, mt[n], cap, f"policy.max_{n}")
                 for n, cap in (("ltv", MAX_LTV[app["collateral"]["type"]]), ("dsr", MAX_DSR), ("irr", MAX_IRR)) if mt[n] > cap]
        signals, adverse = [], []
        tamper = max(d["scan"]["tamper_score"] for d in app["documents"])
        if tamper > .45:
            signals.append(reason("DOC_TAMPER_SUSPECTED", "request_info", "tamper_score", tamper, .45))
        if ap["appraised_value"] > ap["reference_value"] * 1.25:
            signals.append(reason("APPRAISAL_GAP", "request_info", "appraisal_gap", ap["appraised_value"] / ap["reference_value"] - 1, .25))
        for v in vers:
            if v["result"] == "fail":
                (signals if v["check_type"] == "credit_bureau" else adverse).append(
                    reason(CODES[v["check_type"]], "request_info" if v["check_type"] == "credit_bureau" else "reject"))
        return {"metrics": mt, "policy_failures": fails, "signals": signals, "adverse": adverse, "missing_documents": []}

    def supply(self, case, doc_types, rng):
        return []

    # ---- scoring only, uses the truth
    def eligible(self, case):
        t, loan, ap = case.truth, case.app["loan"], case.app["collateral"]["appraisal"]
        value = min(ap["reference_value"] * 1.1, ap["appraised_value"])
        return (t["true_monthly_debt"] + loan["monthly_installment"] <= t["true_monthly_income"] * MAX_DSR * .93   # clear cases only: papers and checks are noisy
                and loan["requested_amount"] <= value * .97 * MAX_LTV[case.app["collateral"]["type"]])

    def dump(self):
        return {}

    def restore(self, state):
        pass

    def entitled_amount(self, case):
        """What the lender would have lent had it known the truth."""
        t, loan = case.truth, case.app["loan"]
        m = set(t["fraud_types"])
        if m & {"ownership_fraud", "identity_misuse", "nominee_borrower"}:
            return 0
        cap = max(0, t["true_monthly_income"] * MAX_DSR - t["true_monthly_debt"]) / installment(1, loan["annual_rate"], loan["term_months"])
        ltv = t["true_collateral_value"] * MAX_LTV[case.app["collateral"]["type"]]
        return min(cap, ltv, loan["requested_amount"]) / (2 if "double_pledge" in m else 1)
