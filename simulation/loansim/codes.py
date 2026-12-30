"""ค่าคงที่ของรูปแบบข้อมูล ชื่อเหล่านี้ใช้เป็น node ใน knowledge/network graph ได้"""

COLLATERAL_TYPES = ("motorcycle", "car", "pickup", "truck_10w", "farm_vehicle", "land", "housing")
VEHICLE_TYPES = COLLATERAL_TYPES[:5]
OCCUPATIONS = ("salaried", "government", "business_owner", "freelance", "farmer", "driver", "daily_wage")

FRAUD_TYPES = (
    "income_inflation", "occupation_fabrication", "document_forgery", "collateral_overvaluation",
    "condition_misrepresentation", "double_pledge", "ownership_fraud", "identity_misuse",
    "nominee_borrower", "debt_concealment",
)

# มีเฉพาะในโลกแบบ v2 (load_config(profile="v2")) ร่องรอยอยู่ข้ามใบสมัคร ไม่ได้อยู่ในใบเดียว
FRAUD_TYPES_V2 = ("loan_stacking", "appraiser_collusion", "employer_collusion", "staged_income")

# มีเฉพาะ profile v3 ขึ้นไป: กู้โดยตั้งใจจ่ายไม่กี่งวดแล้วทิ้งหนี้
FRAUD_TYPES_V3 = ("strategic_default",)

# มีเฉพาะ profile v5 ขึ้นไป: ขบวนการจัดหารถที่ไม่ใช่ของผู้กู้มาจำนำ ใช้ได้กับยานพาหนะเท่านั้น
FRAUD_TYPES_V5 = ("vehicle_ring",)

# ลูกเล่นที่ลูกค้าเลือกได้ใน v2
TACTICS = ("ask_level", "pledge_gap_hours", "channel", "avoid_ring")
CHANNELS = ("branch", "online")

# การตรวจของทุก profile; v5 เพิ่ม previous_owner_check, v6 เพิ่ม income_issuer_check รายการจริงของแต่ละโลกคือ cfg["checks"]
CHECK_TYPES = (
    "credit_bureau", "internal_duplicate_search", "registry_lookup", "identity_check",
    "employer_callback", "income_crosscheck", "second_appraisal", "field_visit",
)

# ไม่ผ่านเกณฑ์สินเชื่อปกติ
POLICY_CODES = {
    "LTV_OVER_LIMIT": "วงเงินต่อมูลค่าหลักประกันเกินเกณฑ์",
    "DSR_OVER_LIMIT": "ภาระหนี้ต่อรายได้เกินเกณฑ์",
    "RESIDUAL_INCOME_LOW": "เงินเหลือหลังชำระหนี้ไม่พอดำรงชีพ",
    "IRR_OVER_LEGAL_CAP": "ดอกเบี้ยรวมค่าธรรมเนียมเกินเพดานกฎหมาย ต้องปรับเงื่อนไข",
    "INCOME_BELOW_MIN": "รายได้ต่ำกว่าขั้นต่ำ",
    "AGE_OUT_OF_RANGE": "อายุไม่อยู่ในเกณฑ์",
    "JOB_TENURE_SHORT": "อายุงานสั้นกว่าเกณฑ์",
    "TERM_OVER_LIMIT": "ระยะเวลาผ่อนเกินเกณฑ์",
    "AMOUNT_OVER_LIMIT": "วงเงินเกินเพดานผลิตภัณฑ์",
    "COLLATERAL_TOO_OLD": "หลักประกันอายุเกินเกณฑ์",
    "CREDIT_OVERDUE": "มีประวัติค้างชำระเกินเกณฑ์",
}

# สัญญาณผิดปกติ ยังไม่ใช่ข้อสรุปว่าทุจริต
SIGNAL_CODES = {
    "DOC_MISSING": "เอกสารไม่ครบ",
    "DOC_TAMPER_SUSPECTED": "เอกสารมีสัญญาณถูกแก้ไข",
    "INCOME_DOC_MISMATCH": "รายได้ที่แจ้งไม่ตรงกับเอกสาร",
    "OWNER_DOC_MISMATCH": "ชื่อเจ้าของในเอกสารหลักประกันไม่ตรงผู้กู้",
    "APPRAISAL_GAP": "ราคาประเมินสูงกว่าราคากลางผิดปกติ",
    "DEBT_UNDISCLOSED": "พบหนี้ที่ไม่ได้แจ้ง",
    "DUPLICATE_PERSON": "ผู้กู้มีใบสมัครอื่น",
    "REPAYMENT_RISK": "มีความเสี่ยงสูงที่จะไม่ชำระหนี้คืน",
    "SHARED_CONTACT": "ใช้เบอร์หรือที่อยู่ร่วมกับผู้กู้รายอื่น",
    "RECENT_TRANSFER": "รถเพิ่งเปลี่ยนชื่อเจ้าของ",
    "TRANSFER_PENDING": "แจ้งโอนรถแล้ว แต่ทะเบียนยังไม่อัปเดต",
    "HOLDING_MISMATCH": "ระยะเวลาที่แจ้งว่าถือครองไม่ตรงกับวันโอนในทะเบียน",
    "VEHICLE_USE_MISMATCH": "การใช้รถไม่สอดคล้องกับผู้กู้",
}

# ผลตรวจสอบที่ขัดกับใบสมัครอย่างชัดเจน
ADVERSE_CODES = {
    "DUPLICATE_COLLATERAL": "หลักประกันนี้ถูกยื่นในใบสมัครอื่น",
    "OWNER_MISMATCH": "ทะเบียนระบุเจ้าของเป็นบุคคลอื่น",
    "LIEN_FOUND": "หลักประกันติดภาระผูกพัน",
    "IDENTITY_NOT_MATCHED": "ตัวตนไม่ตรงกับหลักฐาน",
    "EMPLOYMENT_NOT_CONFIRMED": "ยืนยันอาชีพหรือนายจ้างไม่ได้",
    "INCOME_NOT_SUPPORTED": "ผลตรวจรายได้ต่ำกว่าที่แจ้ง",
    "SECOND_APPRAISAL_LOW": "ผลประเมินซ้ำต่ำกว่าราคาประเมินเดิม",
    "COLLATERAL_NOT_SEEN": "ลงพื้นที่แล้วไม่พบหลักประกัน",
    "BORROWER_NOT_USER": "ผู้กู้ไม่ใช่ผู้ใช้เงินหรือผู้ใช้ทรัพย์จริง",
    "INCOME_DOC_NOT_CONFIRMED": "ผู้ออกเอกสารรายได้ไม่ยืนยันว่าเอกสารถูกต้อง",
    "PREVIOUS_OWNER_DISPUTES": "เจ้าของเดิมไม่ยืนยันว่าขายหรือยกรถให้ผู้กู้",
}

PROCESS_CODES = {
    "ALL_CHECKS_PASSED": "ผ่านเกณฑ์และการตรวจสอบที่กำหนด",
    "RANDOM_FIELD_VISIT": "สุ่มลงพื้นที่ตรวจ",
    "UNRESOLVED_AFTER_MAX_ROUNDS": "ยังหาข้อสรุปไม่ได้เมื่อครบจำนวนรอบ",
}

MESSAGES = {**POLICY_CODES, **SIGNAL_CODES, **ADVERSE_CODES, **PROCESS_CODES}


def fraud_types(cfg):
    """กลโกงที่ใช้ได้กับ config นี้"""
    version = cfg["world"].get("version", 1)
    return (FRAUD_TYPES + (FRAUD_TYPES_V2 if version >= 2 else ()) + (FRAUD_TYPES_V3 if version >= 3 else ())
            + (FRAUD_TYPES_V5 if version >= 5 else ()))
