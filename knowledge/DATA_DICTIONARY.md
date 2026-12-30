# พจนานุกรมข้อมูล knowledge

ข้อมูลทั้งหมดเป็นข้อมูลสังเคราะห์ เงินเป็นบาท อัตราส่วนเป็นทศนิยม (0.70 = 70%) เวลาในโลกจำลองเป็น +07:00
ไฟล์นี้สร้างจาก `loankb/dictionary.py` ให้แก้ที่นั่นแล้วรัน `python -m loankb.dictionary DATA_DICTIONARY.md`

## ตารางแบนสำหรับ risk score

1 แถวต่อ 1 ใบสมัครที่ตัดสินจบแล้ว

| ขึ้นต้น | ใช้อย่างไร |
|---|---|
| `x_app_` | feature ที่รู้ตั้งแต่ยื่นใบสมัคร |
| `x_ver_` | feature ที่รู้หลังตรวจสอบ ก่อนตัดสินรอบสุดท้าย |
| `d_` | คำตัดสินของเจ้าหน้าที่ **ไม่ควรใช้เป็น feature** เพราะโมเดลจะเลียนแบบเจ้าหน้าที่แทนที่จะหาทุจริต |
| `y_` | เฉลย ใช้เป็นป้ายเท่านั้น **ห้ามใช้เป็น feature** |
| `id_` | กุญแจ เวลา และกลุ่ม ไม่ใช่ feature |
| `w_` | น้ำหนักของแถว |

ข้อควรระวัง
- แบ่ง train/test ตาม `id_split_group` และควรให้ test เป็นช่วงเวลาหลัง train เพราะ agent ทั้งสองปรับตัวตลอด
- คนเดิมหรือหลักประกันเดิมอาจอยู่ในหลายแผน (profile v2) ถ้าต้องการแยกให้ขาด ให้กันแถวใน test ที่ `id_applicant` หรือ `id_collateral` ซ้ำกับ train ออก
- การรันต่างชุดที่ใช้ seed เดียวกันมีผู้กู้และหลักประกันซ้ำกันบางส่วน (เช่น 3 ชุดใน `v3-seed7/`) จึงต้องกันแถวซ้ำแบบข้อบนเมื่อรวมหลายชุด
- `not_run` บอกว่าเจ้าหน้าที่ไม่ได้สั่งตรวจ จึงสะท้อนนโยบายของเจ้าหน้าที่ด้วย ไม่ใช่แค่ความเสี่ยงของลูกค้า
- `good_rejected` รวมคนสุจริตที่ไม่ผ่านเกณฑ์ปกติ เป็นการปฏิเสธผิดคนเมื่อ `y_eligible_on_truth` = 1
- คอลัมน์หนี้เสียมีเฉพาะการรัน profile v3 ขึ้นไป ชุดอื่นเป็นค่าว่าง และ `y_defaulted` เป็น 0 เสมอเมื่อไม่อนุมัติ จึงควรใช้ `y_would_default` เป็นป้าย
- `y_type_document_forgery` เป็นป้ายตามแผนของลูกค้า ในการรัน v1 ถึง v3 บางใบมีป้ายนี้ทั้งที่ไม่มีเอกสารใดเปลี่ยนจริง ให้ใช้ `y_false_items` หรือ `y_n_false_documents` แทน
- ขบวนการเดียวกันส่งหลายใบ (`y_ring_id`) และใช้ผู้แนะนำซ้ำ (`id_referrer`) ให้เก็บทั้งขบวนการไว้ฝั่งเดียวกันเมื่อแบ่ง train/test
- สัดส่วนทุจริตมาจากการตั้งค่าระบบจำลอง คะแนนที่ได้จึงใช้เป็นความน่าจะเป็นจริงในตลาดไม่ได้

| คอลัมน์ | ความหมาย |
|---|---|
| `id_run` | รหัสการรัน |
| `id_application` | รหัสใบสมัคร |
| `id_seq` | ลำดับรอบที่จบ |
| `id_is_sample` | 1 = ข้อมูลตัวอย่าง |
| `id_submitted_at` | เวลายื่นในโลกจำลอง |
| `id_split_group` | กลุ่มที่ต้องอยู่ฝั่งเดียวกันเมื่อแบ่ง train/test (ใบสมัครจากแผนเดียวกัน) |
| `id_applicant` | รหัสผู้กู้ คนเดิมที่กลับมายื่นอาจใช้รหัสเดิม |
| `id_collateral` | รหัสหลักประกัน ชิ้นเดิมอาจอยู่ในหลายใบ |
| `id_referrer` | รหัสผู้แนะนำ |
| `id_appraiser` | รหัสผู้ประเมิน |
| `id_officer` | รหัสเจ้าหน้าที่ |
| `w_sample` | น้ำหนักของแถว ใช้เป็น sample weight ตอนฝึกและคิดอัตรา |
| `x_app_collateral_type` | ประเภทหลักประกัน |
| `x_app_branch` | สาขา |
| `x_app_channel` | ช่องทาง |
| `x_app_occupation` | อาชีพที่แจ้ง |
| `x_app_age` | อายุ (ปี) |
| `x_app_months_in_job` | อายุงานที่แจ้ง (เดือน) |
| `x_app_purpose` | วัตถุประสงค์การกู้ |
| `x_app_declared_income` | รายได้ที่แจ้ง (บาท/เดือน) |
| `x_app_declared_debt` | หนี้ที่แจ้ง (บาท/เดือน) |
| `x_app_requested_amount` | วงเงินที่ขอ (บาท) |
| `x_app_term_months` | จำนวนงวด |
| `x_app_annual_rate` | ดอกเบี้ยต่อปี |
| `x_app_monthly_installment` | ค่างวด (บาท) |
| `x_app_ltv` | วงเงินขอ ÷ ค่าที่ต่ำกว่าระหว่างราคาประเมินกับราคากลาง |
| `x_app_dsr` | (หนี้ที่แจ้ง + ค่างวด) ÷ รายได้ที่แจ้ง |
| `x_app_irr` | IRR รายเดือน × 12 คิดจากเงินที่จ่ายออกหลังหักค่าธรรมเนียม |
| `x_app_household_size` | จำนวนคนในครัวเรือน |
| `x_app_months_at_address` | อยู่ที่ปัจจุบันมากี่เดือน |
| `x_app_declared_expenses` | รายจ่ายที่แจ้ง (บาท/เดือน) |
| `x_app_cash_surplus_ratio` | (รายได้ − รายจ่าย − หนี้ − ค่างวด) ÷ รายได้ ตามที่แจ้ง |
| `x_app_economy_phase` | ภาวะเศรษฐกิจตอนยื่น |
| `x_app_recession` | ความรุนแรงของภาวะถดถอย |
| `x_app_income_index` | ดัชนีรายได้ |
| `x_app_cost_index` | ดัชนีค่าครองชีพ |
| `x_app_fuel_index` | ดัชนีราคาน้ำมัน |
| `x_app_aid_per_adult` | เงินช่วยเหลือจากรัฐต่อผู้ใหญ่ (บาท) |
| `x_app_referral_type` | ชนิดผู้แนะนำ |
| `x_app_months_held` | ถือครองมากี่เดือนตามที่แจ้ง |
| `x_app_acquired_from` | ได้หลักประกันมาจากไหนตามที่แจ้ง |
| `x_app_appraised_to_reference` | ราคาประเมิน ÷ ราคากลาง (สูงกว่า 1 มาก = น่าสงสัย) |
| `x_app_owner_differs` | 1 = เจ้าของหลักประกันที่แจ้งไม่ใช่ผู้กู้ |
| `x_app_declared_lien` | 1 = แจ้งว่าติดภาระผูกพัน |
| `x_app_collateral_other_province` | 1 = หลักประกันอยู่คนละจังหวัดกับผู้กู้ |
| `x_app_vehicle_age` | อายุรถ (ปี) |
| `x_app_mileage_km` | เลขไมล์ |
| `x_app_engine_hours` | ชั่วโมงเครื่องยนต์ (รถเกษตร) |
| `x_app_condition` | สภาพที่แจ้ง |
| `x_app_area_sqwah` | เนื้อที่ (ตารางวา) |
| `x_app_usable_area_sqm` | พื้นที่ใช้สอย (ตร.ม.) |
| `x_app_building_age` | อายุอาคาร (ปี) |
| `x_app_title_deed_type` | ชนิดเอกสารสิทธิ์ |
| `x_app_n_documents` | จำนวนเอกสาร |
| `x_app_max_tamper_score` | คะแนนสงสัยแก้ไขเอกสารสูงสุด |
| `x_app_min_legibility` | ความชัดของเอกสารต่ำสุด |
| `x_app_doc_holder_mismatch` | จำนวนเอกสารที่ชื่อไม่ตรงกับผู้กู้ |
| `x_app_doc_income_to_declared` | รายได้ต่ำสุดบนเอกสาร ÷ รายได้ที่แจ้ง |
| `x_app_has_national_id_card` | 1 = มีบัตรประชาชน |
| `x_app_has_house_registration` | 1 = มีทะเบียนบ้าน |
| `x_app_has_salary_slip` | 1 = มีสลิปเงินเดือน |
| `x_app_has_bank_statement` | 1 = มีรายการเดินบัญชี |
| `x_app_has_income_certificate` | 1 = มีหนังสือรับรองรายได้ |
| `x_app_has_business_registration` | 1 = มีทะเบียนพาณิชย์ |
| `x_app_has_vehicle_registration` | 1 = มีเล่มทะเบียนรถ |
| `x_app_has_title_deed` | 1 = มีโฉนดหรือเอกสารสิทธิ์ |
| `x_app_has_collateral_photo` | 1 = มีรูปถ่ายหลักประกัน |
| `x_ver_credit_bureau` | ผลตรวจเครดิตบูโร: pass, fail, inconclusive หรือ not_run |
| `x_ver_internal_duplicate_search` | ผลค้นใบสมัครซ้ำภายในบริษัท: pass, fail, inconclusive หรือ not_run |
| `x_ver_registry_lookup` | ผลตรวจทะเบียนกรรมสิทธิ์และภาระผูกพัน: pass, fail, inconclusive หรือ not_run |
| `x_ver_identity_check` | ผลตรวจยืนยันตัวตน: pass, fail, inconclusive หรือ not_run |
| `x_ver_employer_callback` | ผลโทรยืนยันกับนายจ้าง: pass, fail, inconclusive หรือ not_run |
| `x_ver_income_crosscheck` | ผลตรวจสอบรายได้จากแหล่งอื่น: pass, fail, inconclusive หรือ not_run |
| `x_ver_second_appraisal` | ผลประเมินราคาครั้งที่ 2: pass, fail, inconclusive หรือ not_run |
| `x_ver_field_visit` | ผลลงพื้นที่ดูหลักประกัน: pass, fail, inconclusive หรือ not_run |
| `x_ver_previous_owner_check` | ผลยืนยันการขายกับเจ้าของเดิม: pass, fail, inconclusive หรือ not_run |
| `x_ver_income_issuer_check` | ผลยืนยันเอกสารรายได้กับผู้ออก: pass, fail, inconclusive หรือ not_run |
| `x_ver_bureau_debt` | หนี้ตามเครดิตบูโร (บาท/เดือน) |
| `x_ver_bureau_debt_minus_declared` | หนี้ตามบูโร − หนี้ที่แจ้ง (บาท) |
| `x_ver_worst_overdue_days` | ค้างชำระนานสุด (วัน) |
| `x_ver_owner_matches` | ชื่อในทะเบียนตรงกับที่แจ้ง: yes, no, pending (รอโอน ไม่ใช่ไม่ตรง) ว่าง = ไม่ทราบ |
| `x_ver_lien_found` | 1 = ทะเบียนพบภาระผูกพัน |
| `x_ver_last_transfer_days` | โอนครั้งล่าสุดกี่วันก่อน |
| `x_ver_declared_holding_minus_registry_months` | เดือนที่แจ้งว่าถือครอง − เดือนนับจากการโอนในทะเบียน (บวกมาก = แจ้งนานเกินจริง) |
| `x_ver_vehicle_use_matches` | 1 = การใช้รถตรงกับที่แจ้ง |
| `x_ver_recent_inquiries` | จำนวนครั้งที่ยื่นกู้ที่อื่นช่วงล่าสุดตามบูโร |
| `x_ver_n_duplicate_matches` | จำนวนใบสมัครซ้ำที่ค้นพบ ณ ตอนนั้น |
| `x_ver_duplicate_on_collateral` | 1 = พบใบอื่นใช้หลักประกันเดียวกัน |
| `x_ver_duplicate_on_person` | 1 = พบใบอื่นของคนเดียวกัน |
| `x_ver_duplicate_on_contact` | 1 = พบใบอื่นใช้เบอร์หรือที่อยู่เดียวกัน |
| `x_ver_n_documents_added` | จำนวนเอกสารที่ส่งเพิ่มหลังถูกขอ |
| `x_ver_max_tamper_score` | คะแนนสงสัยแก้ไขเอกสารสูงสุด รวมเอกสารที่ส่งเพิ่ม |
| `x_ver_declared_to_estimated_income` | รายได้ที่แจ้ง ÷ รายได้ที่ตรวจได้ |
| `x_ver_appraised_to_second` | ราคาประเมินแรก ÷ ราคาประเมินครั้งที่ 2 |
| `x_ver_ltv` | LTV ที่เจ้าหน้าที่ใช้ตัดสินรอบสุดท้าย |
| `x_ver_dsr` | DSR ที่เจ้าหน้าที่ใช้ตัดสินรอบสุดท้าย |
| `x_ver_irr` | IRR ที่เจ้าหน้าที่ใช้ตัดสินรอบสุดท้าย |
| `x_ver_cash_surplus_ratio` | เงินเหลือ ÷ รายได้ ที่เจ้าหน้าที่คำนวณรอบสุดท้าย |
| `d_outcome` | คำตัดสินสุดท้าย |
| `d_rounds` | จำนวนรอบพิจารณา |
| `d_officer_agent` | เวอร์ชัน agent เจ้าหน้าที่ |
| `d_fraud_score` | คะแนนที่ agent เจ้าหน้าที่ให้ |
| `d_approved_amount` | วงเงินที่อนุมัติ (บาท) |
| `d_approved_to_requested` | วงเงินที่อนุมัติ ÷ วงเงินที่ขอ |
| `d_split_payment` | 1 = แบ่งจ่าย ว่าง = อนุมัติตามที่ขอหรือไม่อนุมัติ |
| `d_decided_at` | เวลาตัดสินรอบสุดท้าย |
| `y_is_fraud` | **ป้ายหลักสำหรับคะแนนทุจริต** 1 = ทุจริตจริง |
| `y_result` | ผลของรอบ (4 แบบ) |
| `y_fraud_approved` | 1 = ทุจริตและผ่านอนุมัติ |
| `y_eligible_on_truth` | 1 = ถ้าแจ้งความจริงทั้งหมดจะผ่านเกณฑ์ปกติ ใช้แยกการปฏิเสธผิดคน |
| `y_would_default` | **ป้ายหลักสำหรับคะแนนหนี้เสีย** 1 = ถ้าอนุมัติจะเป็นหนี้เสีย (มีทุกใบ) |
| `y_default_type` | strategic = ตั้งใจทิ้ง, hardship = ผ่อนไม่ไหว |
| `y_defaulted` | 1 = อนุมัติแล้วเป็นหนี้เสียจริง |
| `y_credit_loss_thb` | ขาดทุนจากหนี้เสีย (บาท) |
| `y_kept_thb` | เงินที่ผู้กู้ได้ไป หักที่จ่ายคืนและมูลค่าที่ถูกยึด (บาท) |
| `y_profit_thb` | กำไรของบริษัท (บาท) |
| `y_months_paid` | จำนวนงวดที่จ่าย ว่างถ้าไม่อนุมัติ |
| `y_offer_accepted` | 0 = ลูกค้าไม่รับข้อเสนอ |
| `y_disbursed_thb` | เงินที่จ่ายจริง (บาท) |
| `y_second_part_released` | แบ่งจ่าย: 1 = จ่ายส่วนที่ 2 แล้ว |
| `y_collateral_outcome` | ชะตาของหลักประกันเมื่อผิดนัด: sold, missing หรือ claimed |
| `y_ring_id` | รหัสขบวนการจัดหารถ |
| `y_transfer_status` | สถานะการโอนจริง |
| `y_repayment_known_at` | เวลาที่เริ่มรู้ผลการผ่อน |
| `y_loss_exposure_thb` | วงเงินที่เสี่ยงเสียหาย (บาท) |
| `y_strategy_id` | กลยุทธ์ของ agent ลูกค้า |
| `y_customer_agent` | ผู้สร้างใบสมัคร |
| `y_customer_agent_version` | เวอร์ชัน agent ลูกค้า |
| `y_tactics` | วิธีหลบการตรวจของฝั่งลูกค้า (JSON) |
| `y_n_false_documents` | จำนวนเอกสารเท็จ ว่าง = ยังไม่ได้แยกรายละเอียด |
| `y_false_items` | รายการเท็จในรูป รายการ:วิธี คั่นด้วย | (รายละเอียดเต็มอยู่ในไฟล์ falsifications.csv) |
| `y_type_income_inflation` | 1 = แจ้งรายได้สูงเกินจริง |
| `y_type_occupation_fabrication` | 1 = แจ้งอาชีพหรือนายจ้างเท็จ |
| `y_type_document_forgery` | 1 = ปลอมหรือแก้ไขเอกสาร |
| `y_type_collateral_overvaluation` | 1 = ราคาประเมินสูงเกินจริง |
| `y_type_condition_misrepresentation` | 1 = ปิดบังสภาพหลักประกัน |
| `y_type_double_pledge` | 1 = ใช้หลักประกันเดียวยื่นหลายสาขา |
| `y_type_ownership_fraud` | 1 = ไม่ใช่เจ้าของหรือปิดบังภาระผูกพัน |
| `y_type_identity_misuse` | 1 = ใช้ตัวตนผู้อื่น |
| `y_type_nominee_borrower` | 1 = กู้แทนผู้อื่น |
| `y_type_debt_concealment` | 1 = ปิดบังหนี้เดิม |
| `y_type_loan_stacking` | 1 = คนเดียวยื่นหลักประกันคนละชิ้นหลายสาขาโดยไม่แจ้ง |
| `y_type_appraiser_collusion` | 1 = ผู้ประเมินร่วมมือดันราคา |
| `y_type_employer_collusion` | 1 = นายจ้างร่วมมือออกเอกสารและยืนยันให้ |
| `y_type_staged_income` | 1 = สร้างประวัติรายได้ล่วงหน้า |
| `y_type_strategic_default` | 1 = กู้โดยตั้งใจจ่ายไม่กี่งวดแล้วทิ้ง |
| `y_type_vehicle_ring` | 1 = นำรถของคนอื่นมาจำนำผ่านขบวนการ |

## ตารางในฐานข้อมูล

`obs_` คือสิ่งที่รู้ตอนตัดสินใจ `truth_` คือเฉลยซ่อน `kn_` คือความรู้ที่สรุปหลังจบรอบ

### `run`

การรัน 1 ครั้ง

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `is_sample` | INTEGER | 1 = ข้อมูลตัวอย่างที่แต่งขึ้น, 0 = ผลจากระบบจำลอง |
| `data_schema_version` | TEXT | เวอร์ชันของ DATA_FORMAT.md |
| `ingested_at` | TEXT | เวลาจริงที่บันทึกลงฐานข้อมูล |

### `obs_application`

ใบสมัคร 1 ใบ ตามที่ลูกค้าแจ้ง ยังไม่ได้พิสูจน์ว่าจริง

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `submitted_at` | TEXT | เวลายื่นในโลกจำลอง |
| `branch_id` | TEXT | สาขาที่ยื่น |
| `officer_id` | TEXT | รหัสเจ้าหน้าที่ผู้รับเรื่อง |
| `channel` | TEXT | ช่องทางที่ยื่น |
| `applicant_id` | TEXT | รหัสผู้กู้ |
| `national_id` | TEXT | เลขบัตรประชาชนจำลอง (SYN-) |
| `age` | INTEGER | อายุ (ปี) |
| `applicant_province` | TEXT | จังหวัดของผู้กู้ |
| `occupation` | TEXT | อาชีพที่แจ้ง |
| `employer_name` | TEXT | นายจ้างที่แจ้ง |
| `months_in_job` | INTEGER | อายุงานที่แจ้ง (เดือน) |
| `declared_monthly_income` | INTEGER | รายได้ต่อเดือนที่แจ้ง (บาท) |
| `declared_monthly_debt` | INTEGER | ภาระหนี้ต่อเดือนที่แจ้ง (บาท) |
| `phone_hash` | TEXT | รหัสแทนเบอร์โทร ใช้หาคนใช้เบอร์ซ้ำ |
| `address_hash` | TEXT | รหัสแทนที่อยู่ ใช้หาที่อยู่ซ้ำ |
| `household_size` | INTEGER | จำนวนคนในครัวเรือน |
| `declared_monthly_expenses` | INTEGER | รายจ่ายต่อเดือนที่แจ้ง (บาท) |
| `months_at_address` | INTEGER | อยู่ที่ปัจจุบันมากี่เดือน |
| `collateral_id` | TEXT | รหัสหลักประกัน |
| `collateral_type` | TEXT | ประเภทหลักประกัน (7 ประเภท) |
| `registration_no` | TEXT | เลขทะเบียนหรือเลขโฉนดจำลอง |
| `collateral_province` | TEXT | จังหวัดของหลักประกัน |
| `declared_owner_national_id` | TEXT | เลขบัตรของเจ้าของตามที่แจ้ง |
| `declared_lien` | INTEGER | แจ้งว่าติดภาระผูกพันหรือไม่ (1/0) |
| `collateral_attributes` | TEXT | ลักษณะหลักประกัน เช่น ปี เลขไมล์ เนื้อที่ (JSON) |
| `appraised_value` | INTEGER | ราคาประเมินของสาขา (บาท) |
| `reference_value` | INTEGER | ราคากลางจำลองตามข้อมูลที่แจ้ง (บาท) |
| `appraiser_id` | TEXT | รหัสผู้ประเมิน |
| `appraisal_method` | TEXT | วิธีประเมิน |
| `purpose` | TEXT | วัตถุประสงค์การกู้ |
| `requested_amount` | INTEGER | วงเงินที่ขอ (บาท) |
| `term_months` | INTEGER | จำนวนงวด (เดือน) |
| `annual_rate` | REAL | ดอกเบี้ยต่อปี (0.22 = 22%) |
| `upfront_fees` | INTEGER | ค่าธรรมเนียมแรกเข้า (บาท) |
| `monthly_installment` | INTEGER | ค่างวดต่อเดือน (บาท) |
| `economy_phase` | TEXT | ภาวะเศรษฐกิจตอนยื่น |
| `recession` | REAL | ความรุนแรงของภาวะถดถอย |
| `income_index` | REAL | ดัชนีรายได้ (1.0 = ช่วงปกติ) |
| `cost_index` | REAL | ดัชนีค่าครองชีพ (1.0 = ช่วงปกติ) |
| `fuel_index` | REAL | ดัชนีราคาน้ำมัน (1.0 = ช่วงปกติ) |
| `aid_per_adult` | INTEGER | เงินช่วยเหลือจากรัฐต่อผู้ใหญ่ 1 คน (บาท) |
| `referral_type` | TEXT | ผู้แนะนำ: none, dealer, agent หรือ customer |
| `referrer_id` | TEXT | รหัสผู้แนะนำ |
| `months_held` | INTEGER | ถือครองหลักประกันมากี่เดือนตามที่แจ้ง |
| `acquired_from` | TEXT | ได้มาจาก: new, dealer, private หรือ family ตามที่แจ้ง |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |
| `ingested_at` | TEXT | เวลาจริงที่บันทึกลงฐานข้อมูล |

### `obs_document`

เอกสาร 1 ฉบับในใบสมัคร

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `document_id` | TEXT | รหัสเอกสาร |
| `doc_type` | TEXT | ชนิดเอกสาร |
| `issuer` | TEXT | ผู้ออกเอกสาร |
| `issued_date` | TEXT | วันที่ออก |
| `holder_national_id` | TEXT | เลขบัตรที่ปรากฏบนเอกสาร |
| `tamper_score` | REAL | คะแนนสงสัยว่าถูกแก้ไข 0 ถึง 1 (มีความคลาดเคลื่อน ไม่ใช่เฉลย) |
| `legibility` | REAL | ความชัดของเอกสาร 0 ถึง 1 |
| `fields_json` | TEXT | ข้อมูลที่อ่านได้จากเอกสาร (JSON) |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |
| `received_round` | INTEGER | 0 = มากับใบสมัคร, n = ส่งเพิ่มหลังคำตัดสินรอบ n |

### `obs_verification`

ผลตรวจ 1 รายการ

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `verification_id` | TEXT | รหัสผลตรวจ |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `check_type` | TEXT | ชนิดการตรวจ |
| `round` | INTEGER | รอบพิจารณาที่สั่งตรวจ |
| `completed_at` | TEXT | เวลาที่ผลออกในโลกจำลอง |
| `result` | TEXT | pass, fail หรือ inconclusive (ผิดพลาดได้) |
| `findings_json` | TEXT | สิ่งที่พบ (JSON) |
| `cost_thb` | INTEGER | ค่าใช้จ่ายในการตรวจ (บาท) |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |

### `obs_decision`

คำตัดสิน 1 รอบ

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `decision_id` | TEXT | รหัสคำตัดสิน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `round` | INTEGER | รอบพิจารณา เริ่มที่ 1 |
| `decided_at` | TEXT | เวลาตัดสินในโลกจำลอง |
| `decided_by` | TEXT | ชื่อและเวอร์ชันของ agent เจ้าหน้าที่ |
| `outcome` | TEXT | approve, reject หรือ request_info |
| `is_final` | INTEGER | 1 = คำตัดสินสุดท้าย |
| `ltv` | REAL | วงเงินขอ ÷ มูลค่าหลักประกันที่ใช้ |
| `dsr` | REAL | ภาระหนี้รวมค่างวดใหม่ ÷ รายได้ |
| `irr` | REAL | ผลตอบแทนต่อปีของบริษัท รวมค่าธรรมเนียม |
| `verified_monthly_income` | INTEGER | รายได้ที่เจ้าหน้าที่ใช้คำนวณ (บาท) ไม่ใช่รายได้จริง |
| `total_monthly_debt` | INTEGER | ภาระหนี้รวมต่อเดือนที่ใช้คำนวณ (บาท) |
| `collateral_value_used` | INTEGER | มูลค่าหลักประกันที่ใช้คำนวณ (บาท) |
| `requested_checks` | TEXT | รายการตรวจที่ขอเพิ่ม (JSON) |
| `approved_amount` | INTEGER | วงเงินที่อนุมัติ (บาท) ว่างถ้าไม่อนุมัติ |
| `fraud_score` | REAL | คะแนนทุจริตที่ agent เจ้าหน้าที่ให้ (ถ้ามี) |
| `score_threshold` | REAL | เส้นตัดคะแนนที่ใช้ตอนนั้น |
| `top_features` | TEXT | ปัจจัยที่มีผลต่อคะแนนมากที่สุด (JSON) |
| `requested_documents` | TEXT | เอกสารที่ขอเพิ่ม (JSON) |
| `cash_surplus_ratio` | REAL | (รายได้ − รายจ่ายที่แจ้ง − หนี้รวมค่างวด) ÷ รายได้ |
| `approved_terms` | TEXT | เงื่อนไขที่อนุมัติเมื่อต่างจากที่ขอ เช่น วงเงินลดลงหรือแบ่งจ่าย (JSON) |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |

### `obs_decision_reason`

เหตุผล 1 ข้อของคำตัดสิน

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `decision_id` | TEXT | รหัสคำตัดสิน |
| `position` | INTEGER | ลำดับเหตุผล เริ่มที่ 0 |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `code` | TEXT | รหัสเหตุผล ใช้เป็น node ใน graph ได้ |
| `effect` | TEXT | pass, request_info หรือ reject |
| `message_th` | TEXT | คำอธิบายภาษาไทย |
| `metric` | TEXT | ค่าที่ใช้ตัดสิน |
| `value` | REAL | ค่าที่วัดได้ |
| `threshold` | REAL | เกณฑ์ |
| `config_key` | TEXT | ตำแหน่งของเกณฑ์ใน config |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |

### `truth_run_config`

config ของการรัน

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `config_json` | TEXT | เนื้อหา run.json เช่น seed และค่าที่ตั้ง (JSON) |

### `truth_label`

เฉลยของใบสมัคร 1 ใบ

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `case_id` | TEXT | รวมใบสมัครในแผนเดียวกัน เช่น ยื่น 2 สาขา |
| `is_fraud` | INTEGER | 1 = ทุจริตจริง |
| `customer_agent` | TEXT | ผู้สร้างใบสมัคร: generator หรือชื่อ agent ลูกค้า |
| `customer_agent_version` | TEXT | เวอร์ชัน agent ลูกค้า |
| `strategy_id` | TEXT | รหัสกลยุทธ์ที่ agent ลูกค้าใช้ |
| `episode_no` | INTEGER | ลำดับแคมเปญของ agent ลูกค้า |
| `attempt_no` | INTEGER | ความพยายามครั้งที่เท่าไรในแคมเปญ |
| `sample_weight` | REAL | 1 แถวนี้แทนกี่รอบจริง (1 = เก็บทุกรอบ) |
| `true_monthly_income` | INTEGER | รายได้จริง (บาท) |
| `true_occupation` | TEXT | อาชีพจริง |
| `true_monthly_debt` | INTEGER | หนี้จริงต่อเดือน (บาท) |
| `true_collateral_value` | INTEGER | มูลค่าหลักประกันจริง (บาท) |
| `true_owner` | INTEGER | 1 = เป็นเจ้าของจริง |
| `true_lien` | INTEGER | 1 = ติดภาระผูกพันจริง |
| `tactics` | TEXT | วิธีหลบการตรวจของฝั่งลูกค้า เช่น เว้นช่วงยื่น เลือกช่องทาง (JSON) |
| `true_monthly_expenses` | INTEGER | รายจ่ายจริงต่อเดือน (บาท) |
| `true_household_aid` | INTEGER | เงินช่วยเหลือจากรัฐที่ครัวเรือนได้จริง (บาท) |
| `true_income_shock` | INTEGER | 1 = รายได้สะดุดจริง |
| `true_financial_pressure` | REAL | แรงกดดันทางการเงินจริง 0 ถึง 1 |
| `true_ring_id` | TEXT | รหัสขบวนการจัดหารถ ว่าง = ไม่ใช่ขบวนการ |
| `true_transfer_status` | TEXT | registered โอนแล้ว, pending รอทะเบียน, none ไม่มีการโอน |
| `true_altered_documents` | TEXT | เอกสารที่ถูกแก้จริง (JSON) |
| `n_false_items` | INTEGER | จำนวนรายการเท็จในใบนี้ ว่าง = ยังไม่ได้แยกรายละเอียด |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |

### `truth_manipulation`

วิธีทุจริต 1 แบบในใบสมัคร

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `fraud_type` | TEXT | ชนิดการทุจริต |
| `intensity` | REAL | ความแรงของการบิดเบือน 0 ถึง 1 |

### `truth_falsification`

เอกสารหรือข้อมูลเท็จ 1 รายการในใบทุจริต

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `position` | INTEGER | ลำดับรายการ เริ่มที่ 0 |
| `item` | TEXT | เอกสารหรือข้อมูลที่เท็จ เช่น salary_slip |
| `is_document` | INTEGER | 1 = เป็นเอกสาร, 0 = เป็นคำแจ้งหรือพฤติกรรม |
| `method` | TEXT | เท็จแบบไหน เช่น figures_altered |
| `fraud_type` | TEXT | ชนิดการทุจริตที่รายการนี้สังกัด |
| `declared` | ตามข้อมูล | ค่าที่แจ้งหรือที่ปรากฏ (ตัวเลขหรือข้อความ) |
| `actual` | ตามข้อมูล | ค่าจริง |
| `certain` | INTEGER | 0 = อนุมานได้ไม่ชัดว่าฉบับไหนถูกแก้ |
| `gap` | TEXT | found พบแล้ว, checked_but_missed ตรวจแต่ไม่พบ, not_checked ไม่ได้สั่งตรวจ, no_direct_check ไม่มีการตรวจที่พบได้โดยตรง |
| `detection_json` | TEXT | ผลของการตรวจแต่ละอย่างที่พบเรื่องนี้ได้ (JSON) |
| `signals_json` | TEXT | สัญญาณในใบสมัครขึ้นหรือไม่ (JSON) |
| `summary_th` | TEXT | สรุปภาษาไทย |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |

### `truth_outcome`

ผลของรอบที่จบแล้ว

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `seq` | INTEGER | ลำดับรอบที่จบ เพิ่มขึ้นเสมอ |
| `run_id` | TEXT | รหัสการรัน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `result` | TEXT | fraud_approved, fraud_blocked, good_approved หรือ good_rejected |
| `winner` | TEXT | customer, officer หรือ none |
| `rounds` | INTEGER | จำนวนรอบพิจารณา |
| `decisive_codes` | TEXT | รหัสเหตุผลที่ชี้ขาด (JSON) |
| `loss_exposure_thb` | INTEGER | วงเงินที่เสี่ยงเสียหาย (บาท) |
| `verification_cost_thb` | INTEGER | ค่าตรวจรวม (บาท) |
| `recorded_at` | TEXT | เวลาจริงที่บันทึกลงฐานข้อมูล |
| `eligible_on_truth` | INTEGER | 1 = ถ้าแจ้งความจริงทั้งหมดจะผ่านเกณฑ์ปกติ |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |
| `would_default` | INTEGER | 1 = ถ้าอนุมัติจะเป็นหนี้เสีย (มีทุกใบ) |
| `default_type` | TEXT | strategic = ตั้งใจทิ้ง, hardship = ผ่อนไม่ไหว |
| `defaulted` | INTEGER | 1 = อนุมัติแล้วเป็นหนี้เสียจริง |
| `credit_loss_thb` | INTEGER | ขาดทุนจากหนี้เสีย (บาท) |
| `kept_thb` | INTEGER | เงินที่ผู้กู้ได้ไป หักที่จ่ายคืนและมูลค่าที่ถูกยึด (บาท) |
| `profit_thb` | INTEGER | กำไรของบริษัทจากใบนี้ (บาท) |
| `offer_accepted` | INTEGER | 0 = ลูกค้าไม่รับข้อเสนอ จึงไม่เกิดสินเชื่อ |

### `post_repayment`

ประวัติผ่อนของใบที่อนุมัติ รู้ได้หลัง `known_at` เท่านั้น

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `statuses` | TEXT | เดือนละ 1 ตัว: P จ่าย, M ไม่จ่าย |
| `months_paid` | INTEGER | จำนวนงวดที่จ่าย |
| `defaulted` | INTEGER | 1 = หนี้เสีย (ค้างติดกัน 3 งวด) |
| `default_month` | INTEGER | งวดที่กลายเป็นหนี้เสีย |
| `outstanding_thb` | INTEGER | ยอดคงค้าง (บาท) |
| `recovered_thb` | INTEGER | เงินที่ได้คืนจากหลักประกัน (บาท) |
| `known_at` | TEXT | เวลาในโลกจำลองที่เริ่มรู้ผลนี้ |
| `extra_json` | TEXT | field ที่ schema ยังไม่รู้จัก เก็บไว้ไม่ให้หาย (JSON) |
| `collateral_outcome` | TEXT | เมื่อผิดนัด: sold ยึดขายได้, missing หาไม่พบ, claimed ถูกเจ้าของจริงหรือเจ้าหนี้อื่นทวงคืน |
| `disbursed_thb` | INTEGER | เงินที่จ่ายให้ผู้กู้จริง (บาท) |
| `second_part_released` | INTEGER | แบ่งจ่าย: 1 = จ่ายส่วนที่ 2 แล้ว ว่าง = ไม่ได้แบ่ง |

### `kn_lesson`

บทเรียนที่เขียนหลังจบรอบ

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `lesson_id` | INTEGER | รหัสบทเรียน |
| `run_id` | TEXT | รหัสการรัน |
| `application_id` | TEXT | รหัสใบสมัคร (ไม่ซ้ำภายในการรันเดียวกัน) |
| `side` | TEXT | บทเรียนของฝั่ง officer หรือ customer |
| `author` | TEXT | ผู้เขียน |
| `lesson_text` | TEXT | เนื้อหาบทเรียน |
| `created_at` | TEXT | เวลาจริงที่เขียน |

### `kn_rollup`

จำนวนรอบทั้งหมด รวมรอบที่ไม่ได้เก็บรายละเอียด นับเฉพาะที่ส่งผ่าน record_batch

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `day` | TEXT | วันที่ตัดสินในโลกจำลอง |
| `collateral_type` | TEXT | ประเภทหลักประกัน |
| `fraud_types` | TEXT | ชุดวิธีทุจริต (JSON) |
| `officer_agent_version` | TEXT | เวอร์ชัน agent เจ้าหน้าที่ |
| `result` | TEXT | ผลของรอบ |
| `n` | INTEGER | จำนวนรอบทั้งหมด |
| `n_kept` | INTEGER | จำนวนรอบที่เก็บรายละเอียดไว้ |
| `n_defaulted` | INTEGER | จำนวนใบที่เป็นหนี้เสีย |
| `credit_loss_thb` | INTEGER | ขาดทุนจากหนี้เสียรวม (บาท) |

### `kn_batch`

ชุดที่บันทึกแล้ว ใช้กันการบันทึกซ้ำ

| คอลัมน์ | ชนิด | ความหมาย |
|---|---|---|
| `run_id` | TEXT | รหัสการรัน |
| `batch_id` | TEXT | รหัสชุด |
| `n_cases` | INTEGER | จำนวนรอบในชุด |
| `recorded_at` | TEXT | เวลาจริงที่บันทึกลงฐานข้อมูล |
