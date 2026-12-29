"""สร้างข้อมูลตัวอย่าง (สังเคราะห์ล้วน) ตาม DATA_FORMAT.md ไว้ลองหน้า monitoring
ความสัมพันธ์ในข้อมูลนี้ผู้เขียนโค้ดใส่เอง จึงใช้สรุปเรื่องทุจริตจริงไม่ได้"""
import json, random, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

N = 6000
COL = {"motorcycle": (45e3, .24), "car": (380e3, .18), "pickup": (450e3, .2), "truck_10w": (1.6e6, .08),
       "farm_vehicle": (420e3, .1), "land": (1.2e6, .11), "housing": (2.1e6, .09)}
BR = ["BKK01", "BKK02", "CNX01", "KKC01", "NMA01", "SKA01"]
OCC = ["salaried", "government", "business_owner", "freelance", "farmer", "driver", "daily_wage"]
VEH = {"motorcycle", "car", "pickup", "truck_10w", "farm_vehicle"}
FT = ["income_inflation", "occupation_fabrication", "document_forgery", "collateral_overvaluation",
      "condition_misrepresentation", "double_pledge", "ownership_fraud", "identity_misuse",
      "nominee_borrower", "debt_concealment"]
# กลยุทธ์ -> ผลตรวจที่มีโอกาสจับได้
CHECK = {"income_inflation": "income_crosscheck", "occupation_fabrication": "employer_callback",
         "collateral_overvaluation": "second_appraisal", "condition_misrepresentation": "field_visit",
         "double_pledge": "internal_duplicate_search", "ownership_fraud": "registry_lookup",
         "identity_misuse": "identity_check", "nominee_borrower": "field_visit",
         "debt_concealment": "credit_bureau", "document_forgery": "identity_check"}
CATCH = {"double_pledge": .45, "nominee_borrower": .4, "condition_misrepresentation": .5, "document_forgery": .3}
CODE = {"income_crosscheck": "INCOME_MISMATCH", "employer_callback": "EMPLOYMENT_NOT_CONFIRMED",
        "second_appraisal": "APPRAISAL_MISMATCH", "field_visit": "FIELD_VISIT_FAILED",
        "internal_duplicate_search": "DUPLICATE_APPLICATION", "registry_lookup": "REGISTRY_MISMATCH",
        "identity_check": "IDENTITY_MISMATCH", "credit_bureau": "UNDISCLOSED_DEBT"}


def main(out):
    R = random.Random(20261228)
    out = Path(out)
    fh = {}
    for k in ("officer/applications", "officer/verifications", "officer/decisions", "truth/outcomes"):
        p = out / (k + ".jsonl")
        p.parent.mkdir(parents=True, exist_ok=True)
        fh[k] = p.open("w", encoding="utf-8")
    w = lambda k, o: fh[k].write(json.dumps(o, ensure_ascii=False) + "\n")
    t = datetime(2027, 1, 4, 9, tzinfo=timezone(timedelta(hours=7)))
    weight = dict.fromkeys(FT, 1.0)      # ลูกค้าหันไปใช้กลยุทธ์ที่เคยผ่าน
    skill = dict.fromkeys(FT, 0.0)       # เจ้าหน้าที่เก่งขึ้นเมื่อเคยพลาด
    for i in range(N):
        t += timedelta(minutes=R.expovariate(1 / 9))
        col = R.choices(list(COL), [c[1] for c in COL.values()])[0]
        base = COL[col][0] * R.lognormvariate(0, .3)
        fraud = R.random() < .42
        st = []
        if fraud:
            pool = [s for s in FT if not (s == "condition_misrepresentation" and col == "land")]
            st = [R.choices(pool, [weight[s] for s in pool])[0]]
            if R.random() < .35:
                x = R.choice(pool)
                st += [x] if x not in st else []
        has = set(st)
        ratio = R.gauss(1.0, .06) + (R.uniform(.05, .4) if "collateral_overvaluation" in has else 0)
        ltv = min(1.1, max(.2, R.gauss(.55, .12) + (.12 if has & {"collateral_overvaluation", "nominee_borrower"} else 0)))
        dsr = min(1.2, max(.08, R.gauss(.38, .12) - (.05 if "income_inflation" in has else 0)))
        tam = min(1, max(0, R.gauss(.22, .14) + (R.uniform(.1, .6) if has & {"document_forgery", "income_inflation", "identity_misuse"} else 0)))
        occ = R.choices(OCC, [3, 1, 2, 2, 2, 1, 1] if "occupation_fabrication" not in has else [6, 2, 2, 1, 1, 1, 1])[0]
        job = int(R.expovariate(1 / 50)) if "occupation_fabrication" not in has else int(R.expovariate(1 / 14))
        aid, cid = f"APP-{R.getrandbits(32):08x}", f"CASE-{R.getrandbits(32):08x}"
        w("officer/applications", {"schema_version": "0.1", "application_id": aid, "submitted_at": t.isoformat(timespec="seconds"),
          "branch_id": R.choice(BR), "applicant": {"occupation": occ, "months_in_job": job},
          "collateral": {"type": col, "appraisal": {"appraised_value": round(base * ratio), "reference_value": round(base)}},
          "documents": [{"doc_type": "salary_slip", "scan": {"tamper_score": round(tam, 2)}}]})
        checks = {c for c in CODE if R.random() < .35} | ({"identity_check"} if tam > .6 else set())
        for s in st:
            if R.random() < .45 + skill[s]:
                checks.add(CHECK[s])
        fails = []
        for c in sorted(checks):
            hit = any(CHECK[s] == c and R.random() < CATCH.get(s, .75) for s in st)
            res = "fail" if hit or R.random() < .04 else "inconclusive" if R.random() < .06 else "pass"
            if res == "fail":
                fails.append(c)
            w("officer/verifications", {"verification_id": f"VER-{R.getrandbits(32):08x}", "application_id": aid,
              "check_type": c, "round": 1, "result": res})
        codes = [CODE[c] for c in fails if R.random() < .9]
        codes += ["LTV_OVER_LIMIT"] if ltv > .8 else []
        codes += ["DSR_OVER_LIMIT"] if dsr > .6 else []
        ok = not codes
        amt = round(base * ratio * ltv)
        w("officer/decisions", {"decision_id": f"DEC-{R.getrandbits(32):08x}", "application_id": aid, "round": 1,
          "decided_at": (t + timedelta(hours=2)).isoformat(timespec="seconds"), "decided_by": "sample_officer",
          "outcome": "approve" if ok else "reject", "is_final": True, "approved_amount": amt if ok else None,
          "metrics": {"ltv": round(ltv, 3), "dsr": round(dsr, 3), "irr": round(R.uniform(.15, .235), 3)}})
        for s in st:
            weight[s] = min(4, max(.4, weight[s] * (1.012 if ok else .994)))
            if ok:
                skill[s] = min(.4, skill[s] + .0016)
        w("truth/outcomes", {"application_id": aid, "case_id": cid, "is_fraud": fraud, "fraud_types": st,
          "final_outcome": "approve" if ok else "reject",
          "result": ("fraud_" if fraud else "good_") + (("approved" if ok else ("blocked" if fraud else "rejected"))),
          "winner": "customer" if fraud and ok else "none" if not fraud and not ok else "officer",
          "decisive_codes": codes, "loss_exposure_thb": amt if fraud and ok else 0})
    for f in fh.values():
        f.close()
    print("เขียนข้อมูลตัวอย่าง", N, "รอบ ที่", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "sample_run")
