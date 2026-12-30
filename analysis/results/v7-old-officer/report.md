# ผลวิเคราะห์ 3 แกน

ข้อมูลสังเคราะห์ 4 ชุดสุ่ม 100,000 ใบ ตัดช่วงแรก 50% ที่ agent กำลังเรียนรู้ออก ในวงเล็บคือช่วงระหว่างชุดสุ่ม

- ทุจริตที่ผ่าน: 13.9% (13.0%-14.6%) ของใบทุจริต
- สุจริตที่ถูกสงสัย: 7.8% (7.4%-8.2%) ของคนสุจริตที่ผ่านเกณฑ์
- สุจริตที่ตกเกณฑ์เพราะค่าที่วัดคลาดเคลื่อน (ไม่ได้ถูกสงสัย): 6.0% (5.7%-6.2%)
- ในทุจริตที่ผ่าน 12.8% กู้ยอดเดิมได้อยู่แล้วถ้าพูดความจริง

## แกน 1 และ 2: วิธีทุจริต

| type | n | rate | low | high | rate_alone | blocked_for_right_reason |
|---|---|---|---|---|---|---|
| strategic_default | 27090 | 15.2% | 14.1% | 16.7% | 47.7% | 6.1% |
| staged_income | 13280 | 13.5% | 12.8% | 15.0% | 43.0% | 19.3% |
| appraiser_collusion | 5799 | 12.9% | 10.4% | 15.5% | 46.7% | 35.4% |
| condition_misrepresentation | 11527 | 12.7% | 11.9% | 14.0% | 40.1% | 31.1% |
| double_pledge | 19736 | 7.9% | 7.4% | 8.4% | 22.0% | 60.9% |
| collateral_overvaluation | 3374 | 7.6% | 2.2% | 13.5% | 45.7% | 61.8% |
| employer_collusion | 3477 | 7.4% | 4.5% | 9.6% | 29.1% | 35.2% |
| loan_stacking | 16892 | 7.2% | 6.7% | 7.9% | 20.0% | 56.4% |
| nominee_borrower | 7576 | 6.1% | 5.4% | 6.6% | 23.6% | 57.9% |
| vehicle_ring | 5520 | 6.1% | 4.3% | 7.6% | 22.4% | 78.9% |
| document_forgery | 3785 | 5.8% | 5.3% | 6.3% | 23.6% | 67.8% |
| income_inflation | 2877 | 5.0% | 3.0% | 6.7% | 12.7% | 74.5% |
| debt_concealment | 2218 | 2.2% | 1.6% | 3.2% | 10.9% | 71.5% |
| occupation_fabrication | 2316 | 2.2% | 0.7% | 3.9% | 0.0% | 85.2% |
| identity_misuse | 2437 | 2.1% | 0.9% | 3.0% | 18.2% | 96.6% |
| ownership_fraud | 2251 | 1.4% | 0.4% | 2.0% | 19.2% | 93.0% |

## ด่านที่ควรจับได้

| type | check | state | share_of_type | rate | share_of_approved |
|---|---|---|---|---|---|
| appraiser_collusion | second_appraisal | not_run | 16.2% | 30.3% | 24.2% |
| appraiser_collusion | second_appraisal | pass | 48.1% | 27.9% | 66.1% |
| appraiser_collusion | second_appraisal | inconclusive | 0.9% | 20.0% | 0.9% |
| appraiser_collusion | second_appraisal | fail | 34.6% | 5.2% | 8.8% |
| collateral_overvaluation | second_appraisal | not_run | 6.5% | 25.2% | 10.8% |
| collateral_overvaluation | second_appraisal | pass | 43.4% | 27.2% | 78.3% |
| collateral_overvaluation | second_appraisal | inconclusive | 1.3% | 13.0% | 1.2% |
| collateral_overvaluation | second_appraisal | fail | 48.8% | 3.0% | 9.7% |
| condition_misrepresentation | second_appraisal | not_run | 20.4% | 27.7% | 29.7% |
| condition_misrepresentation | second_appraisal | pass | 48.9% | 23.6% | 60.7% |
| condition_misrepresentation | second_appraisal | inconclusive | 1.1% | 25.8% | 1.6% |
| condition_misrepresentation | second_appraisal | fail | 29.5% | 5.1% | 8.0% |
| debt_concealment | credit_bureau | not_run | 0.0% | - | 0.0% |
| debt_concealment | credit_bureau | pass | 100.0% | 9.5% | 100.0% |
| debt_concealment | credit_bureau | inconclusive | 0.0% | - | 0.0% |
| debt_concealment | credit_bureau | fail | 0.0% | - | 0.0% |
| document_forgery | income_issuer_check | not_run | 8.5% | 22.9% | 22.3% |
| document_forgery | income_issuer_check | pass | 20.7% | 14.2% | 33.6% |
| document_forgery | income_issuer_check | inconclusive | 8.9% | 17.9% | 18.2% |
| document_forgery | income_issuer_check | fail | 61.9% | 3.7% | 25.9% |
| double_pledge | internal_duplicate_search | not_run | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | pass | 28.0% | 36.7% | 95.5% |
| double_pledge | internal_duplicate_search | inconclusive | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | fail | 72.0% | 0.7% | 4.5% |
| employer_collusion | income_crosscheck | not_run | 0.0% | - | 0.0% |
| employer_collusion | income_crosscheck | pass | 76.2% | 13.7% | 94.5% |
| employer_collusion | income_crosscheck | inconclusive | 0.4% | 30.0% | 1.2% |
| employer_collusion | income_crosscheck | fail | 23.3% | 2.0% | 4.3% |
| identity_misuse | identity_check | not_run | 0.0% | - | 0.0% |
| identity_misuse | identity_check | pass | 8.1% | 16.7% | 44.2% |
| identity_misuse | identity_check | inconclusive | 0.2% | 33.3% | 1.9% |
| identity_misuse | identity_check | fail | 91.7% | 1.8% | 53.8% |
| identity_misuse | employer_callback | not_run | 0.0% | - | 0.0% |
| identity_misuse | employer_callback | pass | 20.2% | 5.5% | 36.5% |
| identity_misuse | employer_callback | inconclusive | 0.8% | 0.0% | 0.0% |
| identity_misuse | employer_callback | fail | 79.0% | 2.5% | 63.5% |
| income_inflation | income_crosscheck | not_run | 0.0% | - | 0.0% |
| income_inflation | income_crosscheck | pass | 47.7% | 18.2% | 98.6% |
| income_inflation | income_crosscheck | inconclusive | 0.2% | 25.0% | 0.7% |
| income_inflation | income_crosscheck | fail | 52.1% | 0.1% | 0.7% |
| income_inflation | income_issuer_check | not_run | 20.8% | 7.1% | 16.8% |
| income_inflation | income_issuer_check | pass | 66.6% | 10.2% | 76.9% |
| income_inflation | income_issuer_check | inconclusive | 7.0% | 7.0% | 5.6% |
| income_inflation | income_issuer_check | fail | 5.7% | 1.1% | 0.7% |
| loan_stacking | internal_duplicate_search | not_run | 0.0% | - | 0.0% |
| loan_stacking | internal_duplicate_search | pass | 27.4% | 33.9% | 90.3% |
| loan_stacking | internal_duplicate_search | inconclusive | 0.0% | - | 0.0% |
| loan_stacking | internal_duplicate_search | fail | 72.7% | 1.4% | 9.7% |
| nominee_borrower | field_visit | not_run | 19.8% | 28.3% | 67.2% |
| nominee_borrower | field_visit | pass | 5.5% | 23.4% | 15.4% |
| nominee_borrower | field_visit | inconclusive | 2.9% | 22.3% | 7.6% |
| nominee_borrower | field_visit | fail | 71.8% | 1.1% | 9.8% |
| occupation_fabrication | employer_callback | not_run | 0.0% | - | 0.0% |
| occupation_fabrication | employer_callback | pass | 32.2% | 9.8% | 86.3% |
| occupation_fabrication | employer_callback | inconclusive | 1.6% | 9.1% | 3.9% |
| occupation_fabrication | employer_callback | fail | 66.2% | 0.5% | 9.8% |
| occupation_fabrication | income_issuer_check | not_run | 19.1% | 6.0% | 31.4% |
| occupation_fabrication | income_issuer_check | pass | 64.0% | 3.4% | 58.8% |
| occupation_fabrication | income_issuer_check | inconclusive | 8.8% | 3.3% | 7.8% |
| occupation_fabrication | income_issuer_check | fail | 8.1% | 0.9% | 2.0% |
| ownership_fraud | registry_lookup | not_run | 0.0% | - | 0.0% |
| ownership_fraud | registry_lookup | pass | 9.3% | 5.8% | 25.8% |
| ownership_fraud | registry_lookup | inconclusive | 0.3% | 0.0% | 0.0% |
| ownership_fraud | registry_lookup | fail | 90.4% | 1.7% | 74.2% |
| ownership_fraud | field_visit | not_run | 8.4% | 1.6% | 6.5% |
| ownership_fraud | field_visit | pass | 37.0% | 5.2% | 90.3% |
| ownership_fraud | field_visit | inconclusive | 2.7% | 2.5% | 3.2% |
| ownership_fraud | field_visit | fail | 51.9% | 0.0% | 0.0% |
| staged_income | income_crosscheck | not_run | 0.0% | - | 0.0% |
| staged_income | income_crosscheck | pass | 85.9% | 19.6% | 96.2% |
| staged_income | income_crosscheck | inconclusive | 0.7% | 29.4% | 1.1% |
| staged_income | income_crosscheck | fail | 13.5% | 3.5% | 2.7% |
| vehicle_ring | previous_owner_check | not_run | 0.0% | - | 0.0% |
| vehicle_ring | previous_owner_check | pass | 48.1% | 14.7% | 81.5% |
| vehicle_ring | previous_owner_check | inconclusive | 3.4% | 11.5% | 4.5% |
| vehicle_ring | previous_owner_check | fail | 48.5% | 2.5% | 14.0% |
| vehicle_ring | registry_lookup | not_run | 0.0% | - | 0.0% |
| vehicle_ring | registry_lookup | pass | 88.5% | 9.8% | 100.0% |
| vehicle_ring | registry_lookup | inconclusive | 0.4% | 0.0% | 0.0% |
| vehicle_ring | registry_lookup | fail | 11.1% | 0.0% | 0.0% |
| vehicle_ring | field_visit | not_run | 14.2% | 16.4% | 26.9% |
| vehicle_ring | field_visit | pass | 58.1% | 9.1% | 60.9% |
| vehicle_ring | field_visit | inconclusive | 3.1% | 11.6% | 4.2% |
| vehicle_ring | field_visit | fail | 24.6% | 2.9% | 8.1% |

## จำนวนเรื่องที่โกหกต่อใบ

| lies | n | rate | low | high |
|---|---|---|---|---|
| 1 | 8394 | 34.2% | 30.9% | 36.1% |
| 2 | 16661 | 16.1% | 15.8% | 16.4% |
| 3 | 13855 | 8.0% | 7.8% | 8.5% |
| 4 | 8318 | 2.9% | 2.3% | 3.8% |
| 5 | 1951 | 2.1% | 1.0% | 2.8% |
| 6 | 622 | 0.5% | 0.0% | 1.1% |

## แกน 3: สัญญาณที่ทำให้คนสุจริตโดนสงสัย

| signal | n_fraud | n_honest | seen_in_fraud | seen_in_honest | fraud_still_approved | honest_wrongly_refused | share_of_false_alarms | true_if_1pct_fraud |
|---|---|---|---|---|---|---|---|---|
| ค้นใบซ้ำ: contact | 15681 | 1578 | 44.7% | 4.7% | 1.1% | 35.4% | 19.8% | 8.8% |
| ค้นใบซ้ำ: person | 15455 | 1179 | 44.1% | 3.5% | 1.1% | 44.6% | 18.7% | 11.3% |
| ไม่ผ่าน second_appraisal | 5087 | 1825 | 14.5% | 5.4% | 6.2% | 27.6% | 17.9% | 2.6% |
| เอกสาร: สัญญาณแก้ไข | 3969 | 2653 | 11.3% | 7.8% | 11.6% | 15.2% | 14.4% | 1.4% |
| ลงพื้นที่: ผู้กู้ไม่ใช่ผู้ใช้จริง | 4420 | 528 | 12.6% | 1.6% | 1.1% | 69.3% | 13.0% | 7.5% |
| ค้นใบซ้ำ: collateral | 8873 | 763 | 25.3% | 2.3% | 1.0% | 31.9% | 8.6% | 10.2% |
| ผู้ออกไม่ยืนยันเอกสารรายได้ | 2025 | 495 | 5.8% | 1.5% | 3.5% | 46.9% | 8.2% | 3.8% |
| เจ้าของเดิมไม่ยืนยันการขาย | 3345 | 905 | 9.5% | 2.7% | 4.5% | 22.7% | 7.3% | 3.5% |
| ยืนยันนายจ้างไม่ได้ | 3113 | 969 | 8.9% | 2.9% | 5.9% | 18.6% | 6.4% | 3.0% |
| ราคาประเมินสูงกว่าราคากลาง 25% | 1143 | 540 | 3.3% | 1.6% | 5.7% | 32.8% | 6.3% | 2.0% |
| ไม่ผ่าน income_crosscheck | 2802 | 477 | 8.0% | 1.4% | 3.2% | 28.1% | 4.8% | 5.4% |
| ลงพื้นที่: ไม่พบหลักประกัน | 1819 | 563 | 5.2% | 1.7% | 4.6% | 22.2% | 4.5% | 3.0% |

## ตามลักษณะใบสมัคร

| dimension | value | fraud_n | fraud_rate | honest_n | honest_rate | honest_low | honest_high |
|---|---|---|---|---|---|---|---|
| หลักประกัน | car | 7281 | 12.5% | 5615 | 6.7% | 5.0% | 7.8% |
| หลักประกัน | farm_vehicle | 4010 | 11.8% | 2978 | 7.0% | 6.3% | 7.5% |
| หลักประกัน | housing | 2822 | 12.3% | 2821 | 4.2% | 3.7% | 4.5% |
| หลักประกัน | land | 3369 | 13.8% | 3852 | 3.2% | 2.7% | 4.0% |
| หลักประกัน | motorcycle | 17337 | 16.2% | 9691 | 12.2% | 11.6% | 12.6% |
| หลักประกัน | pickup | 11050 | 13.2% | 8902 | 6.8% | 6.1% | 7.3% |
| หลักประกัน | truck_10w | 3932 | 12.0% | 2130 | 9.5% | 9.1% | 10.0% |
| อาชีพ | business_owner | 8832 | 17.2% | 7432 | 7.6% | 7.0% | 8.1% |
| อาชีพ | daily_wage | 4487 | 12.1% | 2961 | 6.0% | 5.7% | 6.3% |
| อาชีพ | driver | 4938 | 13.6% | 3591 | 8.7% | 7.1% | 10.6% |
| อาชีพ | farmer | 6018 | 14.7% | 4734 | 6.2% | 4.6% | 7.6% |
| อาชีพ | freelance | 4720 | 14.9% | 3756 | 7.2% | 5.0% | 8.3% |
| อาชีพ | government | 3805 | 17.3% | 3468 | 7.1% | 6.4% | 7.8% |
| อาชีพ | salaried | 17001 | 11.5% | 10047 | 9.4% | 9.2% | 9.7% |
| สาขา | BKK01 | 8308 | 13.7% | 6151 | 8.6% | 7.1% | 9.2% |
| สาขา | BKK02 | 8264 | 13.5% | 6171 | 8.5% | 6.5% | 11.8% |
| สาขา | CNX01 | 8246 | 13.6% | 5769 | 8.0% | 7.5% | 8.8% |
| สาขา | NMA01 | 8295 | 14.8% | 6154 | 6.5% | 5.7% | 7.1% |
| สาขา | SKA01 | 8311 | 14.8% | 6093 | 7.1% | 6.7% | 7.4% |
| สาขา | UBN01 | 8377 | 13.2% | 5651 | 8.2% | 6.0% | 9.8% |
| ช่องทาง | branch | 27511 | 13.8% | 23794 | 7.9% | 7.3% | 8.4% |
| ช่องทาง | online | 22290 | 14.1% | 12195 | 7.6% | 7.2% | 8.0% |
| วงเงินที่ขอ | (0.0, 20000.0] | 14741 | 16.3% | 8533 | 11.6% | 10.8% | 12.4% |
| วงเงินที่ขอ | (20000.0, 50000.0] | 6011 | 13.3% | 4858 | 6.8% | 6.0% | 7.3% |
| วงเงินที่ขอ | (50000.0, 100000.0] | 9571 | 14.1% | 8139 | 5.9% | 5.4% | 6.5% |
| วงเงินที่ขอ | (100000.0, 200000.0] | 10988 | 12.5% | 8458 | 6.8% | 5.5% | 7.8% |
| วงเงินที่ขอ | (200000.0, 500000.0] | 6925 | 12.3% | 5029 | 7.3% | 6.9% | 7.7% |
| วงเงินที่ขอ | (500000.0, 1000000000.0] | 1565 | 11.0% | 972 | 6.5% | 5.7% | 7.9% |
| อายุ | (0, 30] | 7329 | 14.2% | 5223 | 7.9% | 7.1% | 8.5% |
| อายุ | (30, 40] | 14491 | 14.2% | 10781 | 7.7% | 7.1% | 7.9% |
| อายุ | (40, 50] | 16896 | 13.8% | 12309 | 7.9% | 7.3% | 8.2% |
| อายุ | (50, 60] | 8797 | 13.9% | 6286 | 7.8% | 6.8% | 8.8% |
| อายุ | (60, 99] | 2288 | 12.7% | 1390 | 7.6% | 6.6% | 9.0% |
| อายุงาน (เดือน) | (0.0, 12.0] | 10229 | 8.6% | 3166 | 14.3% | 12.5% | 15.7% |
| อายุงาน (เดือน) | (12.0, 24.0] | 13429 | 15.4% | 7299 | 7.2% | 6.5% | 7.9% |
| อายุงาน (เดือน) | (24.0, 48.0] | 11414 | 15.3% | 10489 | 7.0% | 6.8% | 7.3% |
| อายุงาน (เดือน) | (48.0, 96.0] | 9092 | 14.9% | 9093 | 7.4% | 6.7% | 8.8% |
| อายุงาน (เดือน) | (96.0, 10000.0] | 5637 | 15.7% | 5942 | 7.1% | 6.1% | 7.8% |
| รายได้ที่แจ้ง | (0.0, 12000.0] | 6759 | 8.9% | 3274 | 5.5% | 4.5% | 6.7% |
| รายได้ที่แจ้ง | (12000.0, 20000.0] | 13552 | 16.2% | 11895 | 6.6% | 6.3% | 7.1% |
| รายได้ที่แจ้ง | (20000.0, 30000.0] | 12181 | 15.2% | 10044 | 7.9% | 7.0% | 9.1% |
| รายได้ที่แจ้ง | (30000.0, 50000.0] | 10714 | 14.1% | 7381 | 8.9% | 7.9% | 10.0% |
| รายได้ที่แจ้ง | (50000.0, 1000000000.0] | 6595 | 11.8% | 3395 | 11.9% | 11.4% | 12.2% |
| LTV | (0.0, 0.2] | 8064 | 10.8% | 8408 | 3.8% | 3.3% | 4.8% |
| LTV | (0.2, 0.4] | 14368 | 13.9% | 10055 | 8.5% | 8.2% | 8.8% |
| LTV | (0.4, 0.5] | 12471 | 16.7% | 8097 | 10.8% | 10.0% | 11.4% |
| LTV | (0.5, 0.6] | 9510 | 17.6% | 6426 | 9.7% | 9.1% | 10.3% |
| LTV | (0.6, 0.7] | 3766 | 8.8% | 2544 | 5.6% | 4.7% | 7.0% |
| LTV | (0.7, 99.0] | 1622 | 0.0% | 459 | 0.0% | 0.0% | 0.0% |
| DSR | (0.0, 0.2] | 16028 | 17.6% | 11871 | 10.1% | 9.9% | 10.4% |
| DSR | (0.2, 0.3] | 6306 | 18.8% | 7869 | 5.9% | 4.9% | 7.0% |
| DSR | (0.3, 0.4] | 8485 | 16.3% | 6915 | 7.7% | 7.0% | 8.5% |
| DSR | (0.4, 0.5] | 7364 | 13.5% | 5308 | 7.0% | 6.3% | 8.8% |
| DSR | (0.5, 0.6] | 5293 | 9.7% | 3267 | 6.4% | 4.9% | 7.9% |
| DSR | (0.6, 99.0] | 6325 | 0.9% | 759 | 4.0% | 3.3% | 4.8% |
| คะแนนแก้ไขเอกสาร | (0.0, 0.3] | 23267 | 14.9% | 18042 | 6.9% | 6.2% | 7.7% |
| คะแนนแก้ไขเอกสาร | (0.3, 0.4] | 16287 | 14.6% | 11998 | 7.7% | 7.0% | 8.1% |
| คะแนนแก้ไขเอกสาร | (0.4, 0.5] | 7044 | 12.7% | 4730 | 8.7% | 7.9% | 9.2% |
| คะแนนแก้ไขเอกสาร | (0.5, 0.6] | 2179 | 8.2% | 1042 | 18.1% | 15.0% | 21.5% |
| คะแนนแก้ไขเอกสาร | (0.6, 1.0] | 1024 | 2.6% | 177 | 22.6% | 17.8% | 29.3% |

## ตามเวลา (แบ่ง 10 ช่วง รวมช่วงเรียนรู้)

| block | fraud_approved | false_alarm | noise_reject | threshold |
|---|---|---|---|---|
| 1 | 13.9% | 9.5% | 6.2% | 0.485 |
| 2 | 14.8% | 7.0% | 6.4% | 0.576 |
| 3 | 13.0% | 6.7% | 7.2% | 0.555 |
| 4 | 12.8% | 7.6% | 7.3% | 0.539 |
| 5 | 13.0% | 8.2% | 7.0% | 0.564 |
| 6 | 12.4% | 7.5% | 6.5% | 0.606 |
| 7 | 14.0% | 9.7% | 6.2% | 0.614 |
| 8 | 15.2% | 6.5% | 6.3% | 0.643 |
| 9 | 14.6% | 8.2% | 5.7% | 0.558 |
| 10 | 13.8% | 7.3% | 5.5% | 0.551 |
