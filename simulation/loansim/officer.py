"""เจ้าหน้าที่พื้นฐานแบบกฎตายตัว ใช้เป็นคู่เทียบ (baseline) ให้ agent ที่เรียนรู้ได้"""
import random

from .policy import assess, latest_checks, reason

# สัญญาณแต่ละแบบต้องตรวจอะไรเพิ่ม
FOLLOW_UP = {
    "DOC_TAMPER_SUSPECTED": ("identity_check", "income_crosscheck", "employer_callback", "income_issuer_check"),
    "INCOME_DOC_MISMATCH": ("income_crosscheck",),
    "OWNER_DOC_MISMATCH": ("registry_lookup", "field_visit"),
    "APPRAISAL_GAP": ("second_appraisal",),
    "DEBT_UNDISCLOSED": ("income_crosscheck",),
    "DUPLICATE_PERSON": ("identity_check", "internal_duplicate_search"),
    "SHARED_CONTACT": ("identity_check", "field_visit"),
    "RECENT_TRANSFER": ("previous_owner_check",),
    "TRANSFER_PENDING": ("previous_owner_check",),
    "HOLDING_MISMATCH": ("previous_owner_check",),
    "VEHICLE_USE_MISMATCH": ("previous_owner_check",),
}


class BaselineOfficer:
    name = "baseline_rules_v0.1"

    def __init__(self, cfg, seed=0):
        self.cfg = cfg
        self.rng = random.Random(f"officer-{seed}")

    def initial_checks(self, application):
        return list(self.cfg["process"]["mandatory_checks"])

    def decide(self, application, verifications, round_no):
        """คืนส่วนเนื้อหาของ decision ตัว runner เติม id และเวลาให้"""
        a = assess(application, verifications, self.cfg)
        checks = latest_checks(verifications)

        def result(outcome, reasons, requested_checks=(), requested_documents=()):
            return {"outcome": outcome, "metrics": a["metrics"], "reasons": reasons,
                    "requested_checks": list(requested_checks), "requested_documents": list(requested_documents)}

        hard = a["policy_failures"] + a["adverse"]
        if hard:
            return result("reject", hard)

        wanted = [c for sig in a["signals"] for c in FOLLOW_UP.get(sig["code"], ()) if c in self.cfg["checks"]]
        reasons = list(a["signals"])
        if round_no == 1 and self.rng.random() < self.cfg["process"]["random_field_visit_rate"]:
            wanted.append("field_visit")
            reasons.append(reason("RANDOM_FIELD_VISIT", "request_info"))
        # ตรวจเฉพาะสิ่งที่ยังไม่ได้ตรวจ หรือผลเดิมยังสรุปไม่ได้
        todo = [c for c in dict.fromkeys([*wanted, *checks])
                if c not in checks or checks[c]["result"] == "inconclusive"]
        if todo or a["missing_documents"]:
            if round_no < self.cfg["process"]["max_rounds"]:
                return result("request_info", reasons, todo, a["missing_documents"])
            return result("reject", [*reasons, reason("UNRESOLVED_AFTER_MAX_ROUNDS", "reject")])
        return result("approve", [reason("ALL_CHECKS_PASSED", "pass")])
