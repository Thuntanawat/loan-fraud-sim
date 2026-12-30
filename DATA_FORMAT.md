# รูปแบบข้อมูล loan-sim — schema_version `0.1`

ข้อมูลสังเคราะห์ทั้งหมด. ทุกไฟล์เป็น JSONL (UTF-8, 1 record ต่อบรรทัด). โค้ดอยู่ที่ `simulation/`.

**ข้อตกลง:** เงิน = บาท (int) · อัตราส่วนและดอกเบี้ย = ทศนิยม (`0.70` = 70%) · ดอกเบี้ย/IRR = ต่อปี · เวลา = ISO 8601 `+07:00` (เวลาในโลกจำลอง) · ID เป็นข้อความสุ่ม ไม่บอกนัยว่าทุจริต · เพิ่ม field ได้ แต่ห้ามเปลี่ยนชื่อหรือความหมายเดิมโดยไม่ขึ้นเลข version · ผู้อ่านต้องข้าม field ที่ไม่รู้จัก

## ใครเห็นอะไร

| ไฟล์ใน `runs/<run_id>/` | เนื้อหา | เจ้าหน้าที่เห็น |
|---|---|---|
| `officer/applications.jsonl` | ใบสมัคร ผู้กู้ หลักประกัน เอกสาร | ใช่ |
| `officer/verifications.jsonl` | ผลการตรวจสอบเพิ่มเติม (มี noise) | ใช่ |
| `officer/decisions.jsonl` | คำตัดสินพร้อมเหตุผล | ใช่ |
| `officer/documents_added.jsonl` | เอกสารที่ผู้กู้ส่งเพิ่มหลังถูกขอ: `application_id, round, documents` (รูปแบบเดียวกับใน Application) | ใช่ |
| `officer/repayments.jsonl` | (v3) ประวัติผ่อนของใบที่อนุมัติ ห้ามให้ agent เจ้าหน้าที่เห็นก่อน `known_at` | ใช่ |
| `truth/ground_truth.jsonl` | **เฉลยซ่อน** ว่าทุจริตจริงหรือไม่ | **ห้าม** |
| `truth/outcomes.jsonl` | เทียบคำตัดสินกับเฉลย ใช้กับ knowledge และ monitoring | **ห้าม** |
| `run.json` | seed, config ที่ใช้, สรุปผล | **ห้าม** |

ทุก record เชื่อมกันด้วย `application_id`. Agent เจ้าหน้าที่ต้องรับข้อมูลจาก `officer/` เท่านั้น

## 1. Application

```json
{
  "schema_version": "0.1",
  "application_id": "APP-9f3a1c20",
  "submitted_at": "2027-01-04T10:32:00+07:00",
  "branch_id": "BKK01",
  "officer_id": "OFF-BKK01-2",
  "channel": "branch",
  "applicant": {
    "applicant_id": "PER-51ab77e0",
    "national_id": "SYN-0000012345",
    "full_name": "ผู้กู้จำลอง 12345",
    "age": 41,
    "province": "กรุงเทพมหานคร",
    "occupation": "salaried",
    "employer_name": "บริษัทจำลอง 17",
    "months_in_job": 38,
    "declared_monthly_income": 28000,
    "declared_monthly_debt": 4500,
    "phone_hash": "ph-83bc",
    "address_hash": "ad-19fe"
  },
  "collateral": {
    "collateral_id": "COL-7d20e4b1",
    "type": "pickup",
    "registration_no": "SYN-REG-004211",
    "province": "กรุงเทพมหานคร",
    "declared_owner_national_id": "SYN-0000012345",
    "declared_lien": false,
    "attributes": {"year": 2020, "mileage_km": 92000, "condition": "good"},
    "appraisal": {
      "appraised_value": 420000,
      "reference_value": 405000,
      "appraiser_id": "APR-BKK01-1",
      "method": "branch",
      "appraised_at": "2027-01-04T09:50:00+07:00"
    }
  },
  "loan": {
    "purpose": "working_capital",
    "requested_amount": 250000,
    "term_months": 48,
    "annual_rate": 0.22,
    "upfront_fees": 1500,
    "monthly_installment": 7877
  },
  "documents": [
    {
      "document_id": "DOC-aa01bb02",
      "doc_type": "salary_slip",
      "issuer": "บริษัทจำลอง 17",
      "issued_date": "2026-12-25",
      "holder_national_id": "SYN-0000012345",
      "fields": {"monthly_income": 28000},
      "scan": {"tamper_score": 0.12, "legibility": 0.94}
    }
  ]
}
```

- `collateral.type`: `motorcycle` `car` `pickup` `truck_10w` `farm_vehicle` `land` `housing`
- `attributes` ของยานพาหนะ: `year, mileage_km, condition` · `farm_vehicle`: `year, engine_hours, condition` · `land`: `area_sqwah, title_deed_type, road_access` · `housing`: `area_sqwah, usable_area_sqm, building_age, condition, title_deed_type`
- `occupation`: `salaried` `government` `business_owner` `freelance` `farmer` `driver` `daily_wage`
- `doc_type`: `national_id_card` `house_registration` `salary_slip` `bank_statement` `income_certificate` `business_registration` `vehicle_registration` `title_deed` `collateral_photo`
- `reference_value` คือราคากลางจำลองตามข้อมูลที่ผู้กู้แจ้ง · `tamper_score` 0–1 เป็นสัญญาณมี noise ไม่ใช่เฉลย
- เอกสาร 1 ชุดเป็นข้อมูลโครงสร้าง ไม่มีภาพจริง

## 2. Verification

```json
{
  "verification_id": "VER-0c11d2e3",
  "application_id": "APP-9f3a1c20",
  "check_type": "employer_callback",
  "round": 1,
  "completed_at": "2027-01-04T14:32:00+07:00",
  "result": "fail",
  "findings": {"employed": false},
  "cost_thb": 50
}
```

- `result`: `pass` `fail` `inconclusive` (มี false positive/negative ตาม config)
- `check_type` และ `findings`:
  - `credit_bureau`: `monthly_debt, worst_overdue_days`
  - `internal_duplicate_search`: `matches` (list ของ `application_id` ที่ใช้คนหรือหลักประกันซ้ำ; มีช่วงหน่วงระหว่างสาขา), `matched_on` (`{application_id: ["collateral"|"person"|"contact"]}`)
  - `registry_lookup`: `owner_matches, lien_found`
  - `identity_check`: `identity_matches`
  - `employer_callback`: `employed`
  - `income_crosscheck`: `estimated_monthly_income`
  - `second_appraisal`: `appraised_value`
  - `field_visit`: `collateral_seen, borrower_is_user`

## 3. Decision

```json
{
  "decision_id": "DEC-5e6f7a8b",
  "application_id": "APP-9f3a1c20",
  "round": 1,
  "decided_at": "2027-01-04T15:00:00+07:00",
  "decided_by": "baseline_rules_v0.1",
  "outcome": "request_info",
  "is_final": false,
  "metrics": {"ltv": 0.5952, "dsr": 0.4420, "irr": 0.2235, "verified_monthly_income": 28000, "total_monthly_debt": 12377, "collateral_value_used": 420000},
  "reasons": [
    {"code": "DOC_TAMPER_SUSPECTED", "effect": "request_info", "message_th": "เอกสารมีสัญญาณถูกแก้ไข", "metric": "tamper_score", "value": 0.71, "threshold": 0.6, "config_key": "signals.tamper_request_info"}
  ],
  "requested_checks": ["employer_callback", "income_crosscheck"],
  "requested_documents": [],
  "approved_amount": null
}
```

- `outcome`: `approve` `reject` `request_info` · 1 ใบสมัครมีได้หลาย `round`, รอบสุดท้าย `is_final: true`
- `reasons[].effect`: `pass` `request_info` `reject` · `code` เป็นค่าคงที่ ใช้เป็น node ใน graph ได้ (รายการเต็มใน `simulation/loansim/codes.py`)
- `approved_amount` เป็น null เมื่อไม่อนุมัติ

## 4. Ground truth (ซ่อน)

```json
{
  "application_id": "APP-9f3a1c20",
  "case_id": "CASE-31fe0a9c",
  "is_fraud": true,
  "fraud_types": ["income_inflation", "document_forgery"],
  "manipulations": [{"type": "income_inflation", "intensity": 0.6}, {"type": "document_forgery", "intensity": 0.8}],
  "source": "generator",
  "strategy_id": null,
  "true_monthly_income": 16000,
  "true_occupation": "daily_wage",
  "true_monthly_debt": 4500,
  "true_collateral_value": 405000,
  "true_owner": true,
  "true_lien": false
}
```

- `case_id` รวมใบสมัครหลายใบของแผนเดียวกัน (เช่น ยื่น 2 สาขา) · `source`: `generator` หรือชื่อ agent · `strategy_id` ให้ agent ลูกค้าใส่เอง
- `intensity` 0–1
- `fraud_types`:

| code | ความหมาย |
|---|---|
| `income_inflation` | แจ้งรายได้สูงเกินจริง |
| `occupation_fabrication` | แจ้งอาชีพ/นายจ้างเท็จ |
| `document_forgery` | เอกสารถูกปลอมหรือแก้ไข |
| `collateral_overvaluation` | ราคาประเมินสูงเกินจริง |
| `condition_misrepresentation` | ปิดบังสภาพ/อายุการใช้งานจริง |
| `double_pledge` | ใช้หลักประกันเดียวยื่นหลายสาขา |
| `ownership_fraud` | ไม่ใช่เจ้าของ หรือปิดบังภาระผูกพัน |
| `identity_misuse` | ใช้ตัวตนผู้อื่น |
| `nominee_borrower` | กู้แทนผู้อื่น |
| `debt_concealment` | ปิดบังหนี้เดิม |
| `loan_stacking` (v2) | คนเดียวยื่นหลักประกันคนละชิ้นหลายสาขา โดยไม่แจ้งใบอื่น |
| `appraiser_collusion` (v2) | ผู้ประเมินร่วมมือ ดันทั้งราคาประเมินและราคากลาง |
| `employer_collusion` (v2) | นายจ้างร่วมมือ ออกเอกสารและยืนยันอาชีพให้ |
| `staged_income` (v2) | สร้างประวัติรายได้ล่วงหน้า เอกสารจึงตรงกัน |

- (v2) มีเฉพาะการรันด้วย `profile` `"v2"` หรือ `"v2_1"` (ดู `run.json`) และ record มี `tactics` เพิ่ม: `ask_level, pledge_gap_hours, channel, avoid_ring` หรือ `{}`
- ใน v2 คนเดิมใช้ `applicant_id` เดิม และหลักประกันเดิมใช้ `collateral_id` เดิม ทั้งใบสุจริตและทุจริต

## 5. Outcome (ซ่อน, สร้างหลังตัดสินรอบสุดท้าย)

```json
{
  "application_id": "APP-9f3a1c20",
  "case_id": "CASE-31fe0a9c",
  "is_fraud": true,
  "fraud_types": ["income_inflation", "document_forgery"],
  "final_outcome": "reject",
  "result": "fraud_blocked",
  "winner": "officer",
  "rounds": 2,
  "decisive_codes": ["EMPLOYMENT_NOT_CONFIRMED"],
  "eligible_on_truth": false,
  "loss_exposure_thb": 0,
  "verification_cost_thb": 350
}
```

| `result` | ทุจริตจริง | คำตัดสิน | `winner` |
|---|---|---|---|
| `fraud_approved` | ใช่ | approve | `customer` |
| `fraud_blocked` | ใช่ | reject | `officer` |
| `good_approved` | ไม่ | approve | `officer` |
| `good_rejected` | ไม่ | reject | `none` |

`good_rejected` นับรวมคนสุจริตที่ไม่ผ่านเกณฑ์ปกติ (เช่น DSR เกิน) จึงไม่ใช่ความผิดพลาดเสมอไป: เป็นการปฏิเสธผิดคนเมื่อ `eligible_on_truth: true`

- `eligible_on_truth`: ถ้าแจ้งความจริงทั้งหมดจะผ่านเกณฑ์ปกติหรือไม่ (ไม่นับประวัติค้างชำระ)
- `loss_exposure_thb`: วงเงินที่อนุมัติให้ใบทุจริต ยังไม่หักมูลค่าที่ยึดคืนได้
- `collateral_value_used`: ค่าน้อยสุดของราคาประเมิน, ราคากลาง +15%, และราคาประเมินซ้ำ
- `metrics.irr`: IRR รายเดือน × 12 รวมค่าธรรมเนียมแรกเข้า

## วิธีเรียกใช้จากโค้ด

ดู `simulation/README.md` (สร้างใบสมัคร, ตรวจสอบ, คำนวณเกณฑ์, เดินเรื่องจนจบ)

## ส่วนเพิ่มของ profile v3 (เศรษฐกิจและการผ่อน)

- Application: `economy` (`phase, recession, income_index, cost_index, fuel_index, aid_per_adult`; ดัชนี 1.0 = ช่วง normal) และใน `applicant`: `household_size, declared_monthly_expenses, months_at_address`
- `credit_bureau.findings`: `recent_inquiries` (จำนวนการยื่นกู้ที่อื่นล่าสุด 0–10)
- `metrics.cash_surplus_ratio`: (รายได้ − รายจ่ายที่แจ้ง − หนี้รวมค่างวด) / รายได้
- รหัสเหตุผลใหม่ `REPAYMENT_RISK` สำหรับปฏิเสธเพราะเสี่ยงไม่ชำระ (baseline ไม่ใช้)
- `fraud_types` ใหม่: `strategic_default` กู้โดยตั้งใจจ่ายไม่กี่งวดแล้วทิ้ง (`intensity` 1 = งวดเดียว, 0 = 6 งวด)
- Ground truth: `true_monthly_expenses, true_household_aid, true_income_shock, true_financial_pressure` (0–1)

**Repayment** (`officer/repayments.jsonl`):

```json
{"application_id": "APP-9f3a1c20", "statuses": "PMMM", "months_paid": 1, "defaulted": true, "default_month": 4,
 "outstanding_thb": 249500, "recovered_thb": 180000, "known_at": "2027-05-04T10:32:00+07:00"}
```

`statuses` เดือนละ 1 ตัว: `P` จ่าย `M` ไม่จ่าย · ค้างติดกัน 3 งวด = หนี้เสีย · สังเกตไม่เกิน 36 งวด

**Outcome เพิ่ม (ซ่อน):** `would_default` (ถ้าอนุมัติจะผิดนัดหรือไม่ มีทุกใบ), `default_type` (`strategic` ตั้งใจทิ้ง · `hardship` ผ่อนไม่ไหว · null; มีทุกใบ), และเฉพาะใบอนุมัติ (ใบอื่นเป็น 0/false): `defaulted, credit_loss_thb, kept_thb, profit_thb`. `result` และ `winner` ความหมายเดิม ไม่นับหนี้เสียของคนสุจริต

## รายละเอียดการปลอม (`truth/falsifications.jsonl`, ซ่อน)

ใบทุจริตละ 1 บรรทัด ใช้ได้ทุก profile:

```json
{"application_id": "APP-9f3a1c20", "case_id": "CASE-31fe0a9c", "final_outcome": "approve",
 "items": [{"item": "salary_slip", "is_document": true, "method": "figures_altered", "fraud_type": "document_forgery",
   "declared": 28000, "actual": 16000, "certain": true,
   "detection": {"income_crosscheck": "not_run"}, "signals": {"DOC_TAMPER_SUSPECTED": false},
   "gap": "not_checked", "summary_th": "สลิปเงินเดือน: ตัวเลขถูกแก้ให้สูงกว่าจริง"}]}
```

- `item`: เอกสาร `salary_slip, bank_statement, income_certificate, national_id_card, vehicle_registration, title_deed, appraisal_report, employer_confirmation` · ไม่ใช่เอกสาร `income_statement, occupation_statement, ownership_statement, lien_statement, debt_statement, condition_statement, other_applications, borrower_role, repayment_intent`
- `method`: `figures_altered, content_fabricated, issuer_did_not_issue, owner_altered, lien_hidden, belongs_to_other, genuine_by_collusion, genuine_but_staged, value_inflated, false_statement, omission, condition_hidden, same_collateral_reused, parallel_loans, acting_for_other, no_intent_to_repay`
- `detection`: ผลของการตรวจแต่ละอย่างที่พบเรื่องนี้ได้ `caught, missed, inconclusive, not_run` · `signals`: สัญญาณในใบสมัครขึ้นหรือไม่
- `gap`: `found, checked_but_missed, not_checked, no_direct_check` ใช้ตอบว่าทำไมใบที่อนุมัติจึงผ่าน
- (v4) ground truth ของใบที่ปลอมเอกสารมี `true_altered_documents`: list ของ `document_id, doc_type, method` ที่ปลอมจริงตอนยื่น
- ก่อน v4 แผนที่มี `document_forgery` อาจไม่มีเอกสารใดเปลี่ยนจริง ให้ยึด `items` ไม่ใช่ `fraud_types`
- `certain: false` = อนุมานได้ไม่ชัดว่าฉบับไหนถูกแก้ · `declared`/`actual` เป็นตัวเลข ข้อความ หรือ null

## ส่วนเพิ่มของ profile v5 (ขบวนการจัดหารถ)

- Application: `referral` (`type`: `none|dealer|agent|customer`, `referrer_id` หรือ null) และ `collateral.holding` ตามที่แจ้ง (`months_held`, `acquired_from`: `new|dealer|private|family`)
- `registry_lookup.findings`: `last_transfer_days` (int หรือ null) และ `owner_matches` เป็น null ได้เมื่อแจ้งโอนแล้วแต่ทะเบียนยังไม่อัปเดต
- `field_visit.findings`: `vehicle_use_matches` · การตรวจใหม่ `previous_owner_check`: `sale_confirmed`
- สัญญาณ `RECENT_TRANSFER, TRANSFER_PENDING, HOLDING_MISMATCH, VEHICLE_USE_MISMATCH` · ผลตรวจขัดกับใบสมัคร `PREVIOUS_OWNER_DISPUTES`
- Repayment: `collateral_outcome` เมื่อผิดนัด: `sold` ยึดขายได้ · `missing` หาไม่พบ · `claimed` เจ้าของจริงหรือเจ้าหนี้อื่นทวงคืน · null ถ้าไม่ผิดนัด
- `fraud_types` ใหม่: `vehicle_ring` นำรถของคนอื่นมาจำนำผ่านขบวนการ
- Ground truth: `true_ring_id` (null ถ้าไม่ใช่ขบวนการ), `true_transfer_status` (`registered` โอนแล้ว · `pending` รอทะเบียน · `none` ไม่มีการโอน)
- Falsification: `item` `vehicle_source` · `method` `supplied_by_ring, sham_transfer`

## ส่วนเพิ่มของ profile v6 (ข้อเสนอวงเงินอื่น)

- การตรวจใหม่ `income_issuer_check`: `document_confirmed` · ผลตรวจขัดกับใบสมัคร `INCOME_DOC_NOT_CONFIRMED`
- Repayment: `disbursed_thb` (เงินที่จ่ายจริง), `second_part_released` (null ถ้าไม่ได้แบ่งจ่าย)
- เงื่อนไขกู้จาก `loan_terms` ใช้ field เดียวกับ `loan` ถ้าแบ่งจ่ายมี `disbursement`: `first_amount, second_amount, release_after, first_installment, second_installment`

## ประวัติ

- 0.1 + v6 (30 ธ.ค. 2569): เพิ่มข้อเสนอวงเงินอื่นและ `income_issuer_check`; field เดิมไม่เปลี่ยน
- 0.1 + v5 (30 ธ.ค. 2569): เพิ่ม `vehicle_ring`, `previous_owner_check` และที่มาของรถ; field เดิมไม่เปลี่ยน แต่ `owner_matches` เป็น null ได้ใน v5
- 0.1 (29 ธ.ค. 2569): เพิ่ม `truth/falsifications.jsonl`; ไฟล์และ field เดิมไม่เปลี่ยน
- 0.1 + v3 (29 ธ.ค. 2569): เพิ่มเศรษฐกิจ การผ่อน และ `strategic_default`; field เดิมไม่เปลี่ยน
- 0.1 + v2 (29 ธ.ค. 2569): เพิ่มกลโกง 4 แบบและ `tactics` สำหรับ profile v2; field เดิมไม่เปลี่ยน
- 0.1 (28 ธ.ค. 2569): ฉบับแรก; เพิ่ม `documents_added`, `matched_on`, `requested_documents`, `eligible_on_truth` โดยไม่เปลี่ยน field เดิม
