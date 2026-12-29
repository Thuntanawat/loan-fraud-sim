"""เดินเรื่องใบสมัครจนจบ และเทียบผลกับเฉลย"""
import copy
import random
from datetime import datetime, timedelta

from .config import load_config
from .policy import assess
from .world import LoanSim


def process_application(sim, officer, application):
    """คืน (decisions, verifications, documents_added) officer ได้เห็นเฉพาะข้อมูลฝั่งเจ้าหน้าที่"""
    app = copy.deepcopy(application)
    app_id, cfg = app["application_id"], sim.cfg
    decisions, verifications, added = [], [], []
    checks = officer.initial_checks(app)
    for round_no in range(1, cfg["process"]["max_rounds"] + 1):
        verifications += [sim.verify(app_id, c, round_no) for c in dict.fromkeys(checks)]
        d = officer.decide(copy.deepcopy(app), copy.deepcopy(verifications), round_no)
        if round_no == cfg["process"]["max_rounds"] and d["outcome"] == "request_info":
            raise ValueError("officer ต้อง approve หรือ reject ในรอบสุดท้าย")
        times = [v["completed_at"] for v in verifications if v["round"] == round_no] or [app["submitted_at"]]
        decided = max([datetime.fromisoformat(t) for t in times]
                      + [datetime.fromisoformat(app["submitted_at"])
                         + timedelta(hours=(round_no - 1) * cfg["process"]["round_interval_hours"])]) + timedelta(minutes=10)
        rng = random.Random(f"{sim.seed}-dec-{app_id}-{round_no}")
        decisions.append({
            "decision_id": f"DEC-{rng.getrandbits(48):012x}", "application_id": app_id, "round": round_no,
            "decided_at": decided.isoformat(timespec="seconds"), "decided_by": officer.name,
            "outcome": d["outcome"], "is_final": d["outcome"] != "request_info", "metrics": d["metrics"],
            "reasons": d["reasons"], "requested_checks": d.get("requested_checks", []),
            "requested_documents": d.get("requested_documents", []),
            "approved_amount": app["loan"]["requested_amount"] if d["outcome"] == "approve" else None,
        })
        if d["outcome"] != "request_info":
            break
        checks = d.get("requested_checks", [])
        docs = sim.supply_documents(app_id, d.get("requested_documents", []))
        if docs:
            app["documents"] += docs
            added.append({"application_id": app_id, "round": round_no, "documents": docs})
    return decisions, verifications, added


def eligible_on_truth(application, truth, cfg):
    """ถ้าแจ้งข้อเท็จจริงทั้งหมด ใบนี้จะผ่านเกณฑ์สินเชื่อปกติหรือไม่ (ไม่นับประวัติค้างชำระ)"""
    app = copy.deepcopy(application)
    app["applicant"]["declared_monthly_income"] = truth["true_monthly_income"]
    app["applicant"]["declared_monthly_debt"] = truth["true_monthly_debt"]
    app["collateral"]["appraisal"].update(appraised_value=truth["true_collateral_value"],
                                          reference_value=truth["true_collateral_value"])
    for d in app["documents"]:
        if "monthly_income" in d["fields"]:
            d["fields"]["monthly_income"] = truth["true_monthly_income"]
    return truth["true_owner"] and not truth["true_lien"] and not assess(app, [], cfg)["policy_failures"]


def make_outcome(application, truth, decisions, verifications, cfg, repayment=None):
    """repayment = ผลจาก sim.repay (v3) คำนวณให้ทุกใบ รวมใบที่ถูกปฏิเสธ"""
    last = decisions[-1]
    approved, fraud = last["outcome"] == "approve", truth["is_fraud"]
    result = ("fraud_" if fraud else "good_") + ("approved" if approved else ("blocked" if fraud else "rejected"))
    winner = {"fraud_approved": "customer", "good_rejected": "none"}.get(result, "officer")
    extra = {}
    if repayment:
        performance, hidden = repayment
        extra = {"would_default": performance["defaulted"], "default_type": hidden["default_type"],
                 "kept_thb": hidden["kept_thb"] if approved else 0,
                 "defaulted": approved and performance["defaulted"],
                 "credit_loss_thb": hidden["credit_loss_thb"] if approved else 0,
                 "profit_thb": hidden["profit_thb"] if approved else 0}
    return {
        "application_id": application["application_id"], "case_id": truth["case_id"], "is_fraud": fraud,
        "fraud_types": truth["fraud_types"], "final_outcome": last["outcome"], "result": result, "winner": winner,
        "rounds": len(decisions), "decisive_codes": list(dict.fromkeys(r["code"] for r in last["reasons"])),
        "eligible_on_truth": eligible_on_truth(application, truth, cfg),
        "loss_exposure_thb": last["approved_amount"] if result == "fraud_approved" else 0,
        "verification_cost_thb": sum(v["cost_thb"] for v in verifications),
        **extra,
    }


def run_batch(n, fraud_rate, officer_factory, cfg=None, seed=0):
    """สร้างใบสมัครทั้งชุดก่อน แล้วให้เจ้าหน้าที่พิจารณาตามลำดับเวลา; n = จำนวนแผน/ลูกค้า"""
    cfg = copy.deepcopy(cfg or load_config())
    cfg["world"]["retention"] = max(cfg["world"]["retention"], n * 4)   # ต้องจำทั้งชุดจนตัดสินครบ
    sim = LoanSim(cfg, seed)
    pick = random.Random(f"mix-{seed}")
    apps, truths = [], {}
    for _ in range(n):
        if pick.random() < fraud_rate:
            new_apps, new_truths = sim.fraud_applications(sim.random_fraud_plan())
        else:
            a, t = sim.honest_application()
            new_apps, new_truths = [a], [t]
        apps += new_apps
        truths.update((t["application_id"], t) for t in new_truths)
    apps.sort(key=lambda a: a["submitted_at"])
    out = {"applications": apps, "ground_truth": [truths[a["application_id"]] for a in apps],
           "verifications": [], "decisions": [], "documents_added": [], "repayments": [], "outcomes": []}
    officer = officer_factory(sim.cfg, seed)
    for a in apps:
        decisions, verifs, added = process_application(sim, officer, a)
        out["decisions"] += decisions
        out["verifications"] += verifs
        out["documents_added"] += added
        repayment = sim.repay(a["application_id"]) if "repayment" in sim.cfg else None
        if repayment and decisions[-1]["outcome"] == "approve":
            out["repayments"].append(repayment[0])
        out["outcomes"].append(make_outcome(a, truths[a["application_id"]], decisions, verifs, sim.cfg, repayment))
    return out
