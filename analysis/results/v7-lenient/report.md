# ผลวิเคราะห์ 3 แกน

ข้อมูลสังเคราะห์ 4 ชุดสุ่ม 100,000 ใบ ตัดช่วงแรก 50% ที่ agent กำลังเรียนรู้ออก ในวงเล็บคือช่วงระหว่างชุดสุ่ม

- ทุจริตที่ผ่าน: 17.0% (15.6%-18.1%) ของใบทุจริต
- สุจริตที่ถูกสงสัย: 4.7% (4.5%-4.9%) ของคนสุจริตที่ผ่านเกณฑ์
- สุจริตที่ตกเกณฑ์เพราะค่าที่วัดคลาดเคลื่อน (ไม่ได้ถูกสงสัย): 1.8% (1.5%-2.1%)
- ในทุจริตที่ผ่าน 11.5% กู้ยอดเดิมได้อยู่แล้วถ้าพูดความจริง

## แกน 1 และ 2: วิธีทุจริต

| type | n | rate | low | high | rate_alone | blocked_for_right_reason |
|---|---|---|---|---|---|---|
| strategic_default | 28341 | 18.9% | 16.7% | 19.9% | 55.4% | 9.1% |
| appraiser_collusion | 4833 | 16.8% | 10.3% | 21.2% | 59.7% | 42.3% |
| staged_income | 12026 | 16.1% | 13.4% | 18.5% | 48.6% | 19.1% |
| condition_misrepresentation | 11217 | 15.8% | 14.9% | 16.7% | 52.0% | 37.8% |
| double_pledge | 19924 | 9.9% | 9.4% | 10.2% | 21.8% | 62.3% |
| employer_collusion | 3163 | 8.6% | 8.0% | 9.6% | 31.5% | 37.3% |
| nominee_borrower | 5866 | 8.6% | 6.4% | 10.5% | 28.1% | 66.6% |
| loan_stacking | 16683 | 8.5% | 8.0% | 8.9% | 19.6% | 59.1% |
| document_forgery | 3265 | 6.7% | 4.6% | 7.7% | 23.7% | 81.4% |
| vehicle_ring | 5291 | 6.5% | 5.0% | 8.0% | 21.6% | 79.0% |
| income_inflation | 2909 | 6.4% | 3.8% | 7.7% | 11.4% | 72.7% |
| collateral_overvaluation | 2512 | 5.6% | 1.0% | 10.0% | 41.5% | 77.7% |
| debt_concealment | 2375 | 3.1% | 2.5% | 3.4% | 13.3% | 72.0% |
| ownership_fraud | 2269 | 2.6% | 1.3% | 3.5% | 2.1% | 91.7% |
| identity_misuse | 2267 | 2.1% | 1.6% | 2.6% | 11.6% | 95.6% |
| occupation_fabrication | 2132 | 1.9% | 1.5% | 2.5% | 0.0% | 86.2% |

## ด่านที่ควรจับได้

| type | check | state | share_of_type | rate | share_of_approved |
|---|---|---|---|---|---|
| appraiser_collusion | second_appraisal | not_run | 7.0% | 46.3% | 12.2% |
| appraiser_collusion | second_appraisal | pass | 59.8% | 34.8% | 78.6% |
| appraiser_collusion | second_appraisal | inconclusive | 0.4% | 18.2% | 0.2% |
| appraiser_collusion | second_appraisal | fail | 32.9% | 7.2% | 9.0% |
| collateral_overvaluation | second_appraisal | not_run | 3.6% | 33.3% | 9.9% |
| collateral_overvaluation | second_appraisal | pass | 34.7% | 26.2% | 74.5% |
| collateral_overvaluation | second_appraisal | inconclusive | 0.4% | 25.0% | 0.7% |
| collateral_overvaluation | second_appraisal | fail | 61.4% | 3.0% | 14.9% |
| condition_misrepresentation | second_appraisal | not_run | 10.1% | 38.9% | 16.9% |
| condition_misrepresentation | second_appraisal | pass | 57.1% | 28.5% | 70.4% |
| condition_misrepresentation | second_appraisal | inconclusive | 0.7% | 20.0% | 0.6% |
| condition_misrepresentation | second_appraisal | fail | 32.2% | 8.8% | 12.2% |
| debt_concealment | credit_bureau | not_run | 0.0% | - | 0.0% |
| debt_concealment | credit_bureau | pass | 100.0% | 13.2% | 100.0% |
| debt_concealment | credit_bureau | inconclusive | 0.0% | - | 0.0% |
| debt_concealment | credit_bureau | fail | 0.0% | - | 0.0% |
| document_forgery | income_issuer_check | not_run | 0.0% | - | 0.0% |
| document_forgery | income_issuer_check | pass | 26.8% | 16.8% | 44.0% |
| document_forgery | income_issuer_check | inconclusive | 1.1% | 17.4% | 1.8% |
| document_forgery | income_issuer_check | fail | 72.1% | 7.7% | 54.1% |
| double_pledge | internal_duplicate_search | not_run | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | pass | 29.2% | 45.2% | 95.3% |
| double_pledge | internal_duplicate_search | inconclusive | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | fail | 70.8% | 0.9% | 4.7% |
| employer_collusion | income_crosscheck | not_run | 0.0% | - | 0.0% |
| employer_collusion | income_crosscheck | pass | 74.5% | 16.8% | 95.6% |
| employer_collusion | income_crosscheck | inconclusive | 0.1% | 33.3% | 0.4% |
| employer_collusion | income_crosscheck | fail | 25.4% | 2.1% | 4.0% |
| identity_misuse | identity_check | not_run | 0.0% | - | 0.0% |
| identity_misuse | identity_check | pass | 8.2% | 23.7% | 64.6% |
| identity_misuse | identity_check | inconclusive | 0.1% | 0.0% | 0.0% |
| identity_misuse | identity_check | fail | 91.7% | 1.2% | 35.4% |
| identity_misuse | employer_callback | not_run | 0.0% | - | 0.0% |
| identity_misuse | employer_callback | pass | 18.8% | 4.3% | 27.1% |
| identity_misuse | employer_callback | inconclusive | 0.4% | 0.0% | 0.0% |
| identity_misuse | employer_callback | fail | 80.8% | 2.7% | 72.9% |
| income_inflation | income_crosscheck | not_run | 0.0% | - | 0.0% |
| income_inflation | income_crosscheck | pass | 50.0% | 20.9% | 94.1% |
| income_inflation | income_crosscheck | inconclusive | 0.1% | 0.0% | 0.0% |
| income_inflation | income_crosscheck | fail | 49.9% | 1.3% | 5.9% |
| income_inflation | income_issuer_check | not_run | 0.0% | - | 0.0% |
| income_inflation | income_issuer_check | pass | 91.3% | 11.8% | 96.8% |
| income_inflation | income_issuer_check | inconclusive | 2.5% | 4.9% | 1.1% |
| income_inflation | income_issuer_check | fail | 6.2% | 3.9% | 2.1% |
| loan_stacking | internal_duplicate_search | not_run | 0.0% | - | 0.0% |
| loan_stacking | internal_duplicate_search | pass | 26.2% | 40.5% | 87.9% |
| loan_stacking | internal_duplicate_search | inconclusive | 0.0% | - | 0.0% |
| loan_stacking | internal_duplicate_search | fail | 73.8% | 2.0% | 12.1% |
| nominee_borrower | field_visit | not_run | 13.9% | 46.7% | 52.8% |
| nominee_borrower | field_visit | pass | 7.6% | 35.0% | 21.8% |
| nominee_borrower | field_visit | inconclusive | 1.7% | 33.3% | 4.6% |
| nominee_borrower | field_visit | fail | 76.8% | 3.3% | 20.8% |
| occupation_fabrication | employer_callback | not_run | 0.0% | - | 0.0% |
| occupation_fabrication | employer_callback | pass | 30.0% | 9.9% | 90.0% |
| occupation_fabrication | employer_callback | inconclusive | 0.6% | 0.0% | 0.0% |
| occupation_fabrication | employer_callback | fail | 69.5% | 0.5% | 10.0% |
| occupation_fabrication | income_issuer_check | not_run | 0.0% | - | 0.0% |
| occupation_fabrication | income_issuer_check | pass | 88.2% | 3.5% | 95.0% |
| occupation_fabrication | income_issuer_check | inconclusive | 2.6% | 0.0% | 0.0% |
| occupation_fabrication | income_issuer_check | fail | 9.2% | 1.8% | 5.0% |
| ownership_fraud | registry_lookup | not_run | 0.0% | - | 0.0% |
| ownership_fraud | registry_lookup | pass | 10.1% | 18.4% | 45.8% |
| ownership_fraud | registry_lookup | inconclusive | 0.1% | 100.0% | 1.7% |
| ownership_fraud | registry_lookup | fail | 89.9% | 2.4% | 52.5% |
| ownership_fraud | field_visit | not_run | 4.2% | 6.5% | 6.8% |
| ownership_fraud | field_visit | pass | 39.8% | 8.1% | 79.7% |
| ownership_fraud | field_visit | inconclusive | 1.4% | 4.8% | 1.7% |
| ownership_fraud | field_visit | fail | 54.5% | 0.9% | 11.9% |
| staged_income | income_crosscheck | not_run | 0.0% | - | 0.0% |
| staged_income | income_crosscheck | pass | 87.2% | 23.6% | 97.3% |
| staged_income | income_crosscheck | inconclusive | 0.2% | 40.0% | 0.3% |
| staged_income | income_crosscheck | fail | 12.6% | 4.1% | 2.4% |
| vehicle_ring | previous_owner_check | not_run | 0.0% | - | 0.0% |
| vehicle_ring | previous_owner_check | pass | 50.5% | 15.3% | 80.8% |
| vehicle_ring | previous_owner_check | inconclusive | 1.3% | 8.3% | 1.2% |
| vehicle_ring | previous_owner_check | fail | 48.2% | 3.6% | 18.1% |
| vehicle_ring | registry_lookup | not_run | 0.0% | - | 0.0% |
| vehicle_ring | registry_lookup | pass | 89.0% | 10.6% | 98.5% |
| vehicle_ring | registry_lookup | inconclusive | 0.1% | 0.0% | 0.0% |
| vehicle_ring | registry_lookup | fail | 10.9% | 1.3% | 1.5% |
| vehicle_ring | field_visit | not_run | 7.8% | 24.4% | 19.8% |
| vehicle_ring | field_visit | pass | 65.8% | 9.8% | 67.6% |
| vehicle_ring | field_visit | inconclusive | 1.1% | 21.1% | 2.3% |
| vehicle_ring | field_visit | fail | 25.4% | 3.8% | 10.2% |

## จำนวนเรื่องที่โกหกต่อใบ

| lies | n | rate | low | high |
|---|---|---|---|---|
| 1 | 9120 | 38.6% | 35.4% | 41.7% |
| 2 | 17377 | 19.1% | 17.5% | 20.2% |
| 3 | 13278 | 9.5% | 8.2% | 10.1% |
| 4 | 7543 | 3.5% | 2.6% | 4.5% |
| 5 | 1717 | 1.6% | 1.0% | 1.8% |
| 6 | 426 | 0.2% | 0.0% | 1.2% |

## แกน 3: สัญญาณที่ทำให้คนสุจริตโดนสงสัย

| signal | n_fraud | n_honest | seen_in_fraud | seen_in_honest | fraud_still_approved | honest_wrongly_refused | share_of_false_alarms | true_if_1pct_fraud |
|---|---|---|---|---|---|---|---|---|
| ค้นใบซ้ำ: contact | 15476 | 1687 | 44.4% | 4.7% | 1.8% | 25.3% | 24.8% | 8.7% |
| ค้นใบซ้ำ: person | 15150 | 1246 | 43.5% | 3.5% | 1.6% | 33.1% | 24.0% | 11.2% |
| ไม่ผ่าน second_appraisal | 5062 | 2048 | 14.5% | 5.7% | 10.0% | 17.5% | 20.9% | 2.5% |
| ลงพื้นที่: ผู้กู้ไม่ใช่ผู้ใช้จริง | 3665 | 539 | 10.5% | 1.5% | 3.2% | 52.1% | 16.3% | 6.6% |
| เอกสาร: สัญญาณแก้ไข | 3788 | 2831 | 10.9% | 7.9% | 17.0% | 8.4% | 13.8% | 1.4% |
| ค้นใบซ้ำ: collateral | 8461 | 764 | 24.3% | 2.1% | 1.1% | 30.4% | 13.5% | 10.3% |
| ผู้ออกไม่ยืนยันเอกสารรายได้ | 2158 | 686 | 6.2% | 1.9% | 8.2% | 26.4% | 10.5% | 3.2% |
| เจ้าของเดิมไม่ยืนยันการขาย | 3244 | 1032 | 9.3% | 2.9% | 5.5% | 14.0% | 8.4% | 3.2% |
| ไม่ผ่าน income_crosscheck | 2606 | 583 | 7.5% | 1.6% | 4.4% | 21.6% | 7.3% | 4.4% |
| ราคาประเมินสูงกว่าราคากลาง 25% | 1112 | 581 | 3.2% | 1.6% | 9.8% | 20.8% | 7.0% | 1.9% |
| ยืนยันนายจ้างไม่ได้ | 3002 | 1049 | 8.6% | 2.9% | 7.9% | 11.0% | 6.7% | 2.9% |
| ตัวตนไม่ตรง | 1612 | 157 | 4.6% | 0.4% | 1.2% | 50.3% | 4.6% | 9.6% |

## ตามลักษณะใบสมัคร

| dimension | value | fraud_n | fraud_rate | honest_n | honest_rate | honest_low | honest_high |
|---|---|---|---|---|---|---|---|
| หลักประกัน | car | 7989 | 17.8% | 5680 | 5.2% | 4.2% | 6.3% |
| หลักประกัน | farm_vehicle | 4790 | 16.6% | 2955 | 4.5% | 3.5% | 6.1% |
| หลักประกัน | housing | 2740 | 15.8% | 2782 | 1.8% | 1.3% | 2.1% |
| หลักประกัน | land | 3481 | 15.4% | 3861 | 1.9% | 1.5% | 2.3% |
| หลักประกัน | motorcycle | 14789 | 18.1% | 9827 | 6.3% | 5.7% | 6.8% |
| หลักประกัน | pickup | 12119 | 16.1% | 9180 | 4.8% | 4.5% | 5.1% |
| หลักประกัน | truck_10w | 3553 | 16.0% | 2196 | 5.1% | 3.2% | 7.0% |
| อาชีพ | business_owner | 8910 | 20.1% | 7463 | 4.6% | 4.2% | 4.9% |
| อาชีพ | daily_wage | 4448 | 14.9% | 2927 | 3.7% | 3.0% | 4.3% |
| อาชีพ | driver | 4714 | 17.2% | 3731 | 5.0% | 4.2% | 5.7% |
| อาชีพ | farmer | 6368 | 16.8% | 4882 | 3.9% | 2.8% | 5.3% |
| อาชีพ | freelance | 4620 | 18.9% | 3777 | 4.0% | 2.3% | 5.1% |
| อาชีพ | government | 3685 | 21.6% | 3369 | 4.6% | 3.5% | 6.2% |
| อาชีพ | salaried | 16716 | 14.3% | 10332 | 5.7% | 5.3% | 6.3% |
| สาขา | BKK01 | 8294 | 17.1% | 6198 | 4.9% | 4.1% | 6.3% |
| สาขา | BKK02 | 8224 | 16.5% | 6164 | 4.8% | 3.1% | 6.7% |
| สาขา | CNX01 | 8313 | 17.1% | 5940 | 4.5% | 3.9% | 5.4% |
| สาขา | NMA01 | 8186 | 17.3% | 6139 | 4.5% | 4.2% | 4.7% |
| สาขา | SKA01 | 8221 | 18.1% | 6194 | 4.3% | 3.4% | 4.9% |
| สาขา | UBN01 | 8223 | 15.6% | 5846 | 5.4% | 3.3% | 7.8% |
| ช่องทาง | branch | 29098 | 16.9% | 24410 | 4.8% | 4.6% | 5.1% |
| ช่องทาง | online | 20363 | 17.1% | 12071 | 4.5% | 4.3% | 5.2% |
| วงเงินที่ขอ | (0.0, 20000.0] | 12463 | 18.5% | 8632 | 6.0% | 5.5% | 6.4% |
| วงเงินที่ขอ | (20000.0, 50000.0] | 5769 | 15.0% | 4957 | 3.9% | 3.1% | 4.8% |
| วงเงินที่ขอ | (50000.0, 100000.0] | 10476 | 17.3% | 8220 | 4.2% | 3.8% | 4.5% |
| วงเงินที่ขอ | (100000.0, 200000.0] | 11843 | 16.4% | 8571 | 4.7% | 4.1% | 5.6% |
| วงเงินที่ขอ | (200000.0, 500000.0] | 7243 | 17.1% | 5104 | 4.2% | 3.7% | 5.2% |
| วงเงินที่ขอ | (500000.0, 1000000000.0] | 1667 | 14.3% | 997 | 5.2% | 2.9% | 7.5% |
| อายุ | (0, 30] | 7465 | 17.7% | 5426 | 4.5% | 3.1% | 5.2% |
| อายุ | (30, 40] | 14524 | 17.1% | 10804 | 4.9% | 4.4% | 5.5% |
| อายุ | (40, 50] | 16501 | 17.0% | 12323 | 4.6% | 4.2% | 4.9% |
| อายุ | (50, 60] | 8752 | 16.8% | 6470 | 4.7% | 4.4% | 5.1% |
| อายุ | (60, 99] | 2219 | 14.5% | 1458 | 5.0% | 3.3% | 6.4% |
| อายุงาน (เดือน) | (0.0, 12.0] | 10033 | 10.3% | 3300 | 9.1% | 8.2% | 10.5% |
| อายุงาน (เดือน) | (12.0, 24.0] | 12296 | 18.9% | 7239 | 4.5% | 4.0% | 5.0% |
| อายุงาน (เดือน) | (24.0, 48.0] | 11777 | 18.8% | 10507 | 4.1% | 3.9% | 4.2% |
| อายุงาน (เดือน) | (48.0, 96.0] | 9076 | 18.7% | 9295 | 4.5% | 4.2% | 4.7% |
| อายุงาน (เดือน) | (96.0, 10000.0] | 6279 | 17.7% | 6140 | 4.1% | 3.5% | 4.5% |
| รายได้ที่แจ้ง | (0.0, 12000.0] | 6737 | 10.3% | 3153 | 2.5% | 1.6% | 3.5% |
| รายได้ที่แจ้ง | (12000.0, 20000.0] | 13634 | 19.4% | 12195 | 4.2% | 4.0% | 4.8% |
| รายได้ที่แจ้ง | (20000.0, 30000.0] | 12287 | 19.0% | 10170 | 4.8% | 4.2% | 5.2% |
| รายได้ที่แจ้ง | (30000.0, 50000.0] | 10573 | 17.2% | 7534 | 5.5% | 5.3% | 5.9% |
| รายได้ที่แจ้ง | (50000.0, 1000000000.0] | 6230 | 14.4% | 3429 | 6.6% | 5.6% | 7.5% |
| LTV | (0.0, 0.2] | 8599 | 13.3% | 8499 | 2.0% | 1.6% | 2.4% |
| LTV | (0.2, 0.4] | 13471 | 17.0% | 10021 | 4.6% | 4.0% | 5.6% |
| LTV | (0.4, 0.5] | 11588 | 18.6% | 8260 | 6.4% | 6.1% | 6.6% |
| LTV | (0.5, 0.6] | 11606 | 18.7% | 7321 | 6.0% | 5.5% | 6.6% |
| LTV | (0.6, 0.7] | 4118 | 15.5% | 2380 | 4.8% | 4.2% | 5.3% |
| LTV | (0.7, 99.0] | 79 | 0.0% | 0 | - | - | - |
| DSR | (0.0, 0.2] | 14618 | 20.5% | 11871 | 5.8% | 5.1% | 6.3% |
| DSR | (0.2, 0.3] | 6651 | 21.0% | 8180 | 3.4% | 3.1% | 3.7% |
| DSR | (0.3, 0.4] | 8860 | 19.0% | 7149 | 4.3% | 4.2% | 4.5% |
| DSR | (0.4, 0.5] | 7814 | 17.3% | 5386 | 4.7% | 3.5% | 6.0% |
| DSR | (0.5, 0.6] | 7080 | 12.3% | 3393 | 5.0% | 4.1% | 5.7% |
| DSR | (0.6, 99.0] | 4438 | 1.9% | 502 | 3.4% | 1.5% | 5.5% |
| คะแนนแก้ไขเอกสาร | (0.0, 0.3] | 23416 | 18.0% | 18131 | 4.5% | 4.2% | 4.8% |
| คะแนนแก้ไขเอกสาร | (0.3, 0.4] | 16109 | 17.2% | 12348 | 4.3% | 4.0% | 4.7% |
| คะแนนแก้ไขเอกสาร | (0.4, 0.5] | 6930 | 16.2% | 4713 | 5.1% | 4.5% | 5.8% |
| คะแนนแก้ไขเอกสาร | (0.5, 0.6] | 2032 | 11.2% | 1111 | 10.3% | 7.9% | 12.3% |
| คะแนนแก้ไขเอกสาร | (0.6, 1.0] | 974 | 5.2% | 178 | 11.8% | 6.5% | 15.0% |

## ตามเวลา (แบ่ง 10 ช่วง รวมช่วงเรียนรู้)

| block | fraud_approved | false_alarm | noise_reject | threshold |
|---|---|---|---|---|
| 1 | 17.9% | 5.3% | 1.3% | 0.604 |
| 2 | 17.3% | 5.6% | 1.4% | 0.6 |
| 3 | 15.9% | 5.3% | 2.1% | 0.625 |
| 4 | 15.1% | 5.2% | 2.4% | 0.659 |
| 5 | 16.5% | 4.6% | 2.1% | 0.693 |
| 6 | 15.3% | 5.4% | 2.6% | 0.663 |
| 7 | 16.4% | 5.1% | 1.5% | 0.716 |
| 8 | 19.1% | 3.7% | 1.8% | 0.719 |
| 9 | 17.4% | 4.7% | 1.5% | 0.651 |
| 10 | 16.9% | 4.9% | 1.7% | 0.636 |
