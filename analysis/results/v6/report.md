# ผลวิเคราะห์ 3 แกน

ข้อมูลสังเคราะห์ 4 ชุดสุ่ม 160,001 ใบ ตัดช่วงแรก 50% ที่ agent กำลังเรียนรู้ออก ในวงเล็บคือช่วงระหว่างชุดสุ่ม

- ทุจริตที่ผ่าน: 13.8% (13.2%-14.3%) ของใบทุจริต
- สุจริตที่ถูกสงสัย: 7.8% (7.6%-8.0%) ของคนสุจริตที่ผ่านเกณฑ์
- สุจริตที่ตกเกณฑ์เพราะค่าที่วัดคลาดเคลื่อน (ไม่ได้ถูกสงสัย): 6.4% (6.0%-6.9%)
- ในทุจริตที่ผ่าน 16.3% กู้ยอดเดิมได้อยู่แล้วถ้าพูดความจริง

## แกน 1 และ 2: วิธีทุจริต

| type | n | rate | low | high | rate_alone | blocked_for_right_reason |
|---|---|---|---|---|---|---|
| strategic_default | 40736 | 15.3% | 14.9% | 15.9% | 47.0% | 5.5% |
| document_forgery | 17345 | 12.6% | 12.1% | 13.1% | 43.1% | 46.9% |
| condition_misrepresentation | 16178 | 12.3% | 9.4% | 13.2% | 42.8% | 33.7% |
| staged_income | 19741 | 12.3% | 11.5% | 13.0% | 41.0% | 22.3% |
| appraiser_collusion | 9022 | 8.2% | 5.7% | 10.8% | 42.6% | 42.9% |
| collateral_overvaluation | 7266 | 7.0% | 3.5% | 10.1% | 37.3% | 65.9% |
| double_pledge | 28461 | 7.0% | 6.1% | 7.5% | 18.5% | 61.9% |
| nominee_borrower | 10182 | 6.5% | 5.1% | 8.6% | 22.2% | 56.8% |
| loan_stacking | 27133 | 6.4% | 5.8% | 7.3% | 16.4% | 57.9% |
| vehicle_ring | 10918 | 6.1% | 5.7% | 7.0% | 23.8% | 78.4% |
| employer_collusion | 6411 | 5.7% | 5.4% | 6.0% | 27.8% | 36.5% |
| income_inflation | 6309 | 4.9% | 2.1% | 7.3% | 13.8% | 67.5% |
| occupation_fabrication | 4847 | 2.7% | 2.5% | 2.9% | 0.0% | 78.6% |
| ownership_fraud | 3870 | 2.0% | 0.8% | 3.1% | 12.0% | 90.6% |
| debt_concealment | 4032 | 1.4% | 0.9% | 1.9% | 5.2% | 75.3% |
| identity_misuse | 3865 | 1.2% | 1.0% | 1.5% | 7.3% | 96.8% |

## ด่านที่ควรจับได้

| type | check | state | share_of_type | rate | share_of_approved |
|---|---|---|---|---|---|
| appraiser_collusion | second_appraisal | not_run | 9.5% | 33.8% | 20.5% |
| appraiser_collusion | second_appraisal | pass | 41.8% | 25.4% | 67.9% |
| appraiser_collusion | second_appraisal | inconclusive | 0.6% | 22.2% | 0.8% |
| appraiser_collusion | second_appraisal | fail | 48.2% | 3.5% | 10.7% |
| collateral_overvaluation | second_appraisal | not_run | 3.6% | 38.1% | 9.4% |
| collateral_overvaluation | second_appraisal | pass | 42.0% | 27.1% | 77.1% |
| collateral_overvaluation | second_appraisal | inconclusive | 0.6% | 13.6% | 0.6% |
| collateral_overvaluation | second_appraisal | fail | 53.7% | 3.5% | 12.9% |
| condition_misrepresentation | second_appraisal | not_run | 13.1% | 34.9% | 22.0% |
| condition_misrepresentation | second_appraisal | pass | 54.1% | 25.9% | 67.5% |
| condition_misrepresentation | second_appraisal | inconclusive | 0.7% | 19.7% | 0.7% |
| condition_misrepresentation | second_appraisal | fail | 32.1% | 6.3% | 9.8% |
| debt_concealment | credit_bureau | not_run | 0.0% | - | 0.0% |
| debt_concealment | credit_bureau | pass | 100.0% | 7.2% | 100.0% |
| debt_concealment | credit_bureau | inconclusive | 0.0% | - | 0.0% |
| debt_concealment | credit_bureau | fail | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | not_run | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | pass | 26.5% | 38.8% | 94.8% |
| double_pledge | internal_duplicate_search | inconclusive | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | fail | 73.5% | 0.8% | 5.1% |
| employer_collusion | income_crosscheck | not_run | 0.0% | - | 0.0% |
| employer_collusion | income_crosscheck | pass | 75.9% | 11.9% | 97.0% |
| employer_collusion | income_crosscheck | inconclusive | 0.3% | 0.0% | 0.0% |
| employer_collusion | income_crosscheck | fail | 23.8% | 1.2% | 3.0% |
| identity_misuse | identity_check | not_run | 0.0% | - | 0.0% |
| identity_misuse | identity_check | pass | 8.2% | 11.0% | 47.9% |
| identity_misuse | identity_check | inconclusive | 0.4% | 22.2% | 4.2% |
| identity_misuse | identity_check | fail | 91.4% | 1.0% | 47.9% |
| income_inflation | income_crosscheck | not_run | 0.0% | - | 0.0% |
| income_inflation | income_crosscheck | pass | 53.9% | 16.4% | 95.8% |
| income_inflation | income_crosscheck | inconclusive | 0.2% | 16.7% | 0.3% |
| income_inflation | income_crosscheck | fail | 45.9% | 0.8% | 3.9% |
| loan_stacking | internal_duplicate_search | not_run | 0.0% | - | 0.0% |
| loan_stacking | internal_duplicate_search | pass | 26.4% | 35.4% | 93.2% |
| loan_stacking | internal_duplicate_search | inconclusive | 0.0% | - | 0.0% |
| loan_stacking | internal_duplicate_search | fail | 73.6% | 0.9% | 6.9% |
| nominee_borrower | field_visit | not_run | 11.7% | 36.4% | 42.0% |
| nominee_borrower | field_visit | pass | 9.5% | 30.9% | 28.8% |
| nominee_borrower | field_visit | inconclusive | 1.9% | 30.4% | 5.8% |
| nominee_borrower | field_visit | fail | 76.9% | 3.1% | 23.5% |
| occupation_fabrication | employer_callback | not_run | 0.0% | - | 0.0% |
| occupation_fabrication | employer_callback | pass | 32.8% | 7.8% | 54.5% |
| occupation_fabrication | employer_callback | inconclusive | 1.1% | 0.0% | 0.0% |
| occupation_fabrication | employer_callback | fail | 66.1% | 3.2% | 45.5% |
| ownership_fraud | registry_lookup | not_run | 0.0% | - | 0.0% |
| ownership_fraud | registry_lookup | pass | 11.8% | 10.7% | 36.4% |
| ownership_fraud | registry_lookup | inconclusive | 0.2% | 0.0% | 0.0% |
| ownership_fraud | registry_lookup | fail | 88.0% | 2.5% | 63.6% |
| staged_income | income_crosscheck | not_run | 0.0% | - | 0.0% |
| staged_income | income_crosscheck | pass | 85.2% | 20.0% | 95.5% |
| staged_income | income_crosscheck | inconclusive | 0.5% | 15.7% | 0.4% |
| staged_income | income_crosscheck | fail | 14.3% | 5.0% | 4.0% |
| vehicle_ring | previous_owner_check | not_run | 0.0% | - | 0.0% |
| vehicle_ring | previous_owner_check | pass | 49.9% | 15.1% | 76.9% |
| vehicle_ring | previous_owner_check | inconclusive | 1.8% | 15.4% | 2.8% |
| vehicle_ring | previous_owner_check | fail | 48.3% | 4.1% | 20.3% |

## จำนวนเรื่องที่โกหกต่อใบ

| lies | n | rate | low | high |
|---|---|---|---|---|
| 1 | 15060 | 32.2% | 30.8% | 34.0% |
| 2 | 28662 | 15.8% | 15.3% | 16.6% |
| 3 | 19488 | 7.3% | 6.4% | 7.8% |
| 4 | 12145 | 3.2% | 3.0% | 3.8% |
| 5 | 3211 | 1.8% | 1.3% | 2.5% |
| 6 | 3136 | 0.4% | 0.1% | 0.7% |

## แกน 3: สัญญาณที่ทำให้คนสุจริตโดนสงสัย

| signal | n_fraud | n_honest | seen_in_fraud | seen_in_honest | fraud_still_approved | honest_wrongly_refused | share_of_false_alarms | true_if_1pct_fraud |
|---|---|---|---|---|---|---|---|---|
| เอกสาร: สัญญาณแก้ไข | 8843 | 4026 | 16.8% | 7.9% | 12.2% | 21.5% | 20.4% | 2.1% |
| ค้นใบซ้ำ: contact | 22495 | 2296 | 42.8% | 4.5% | 1.1% | 35.4% | 19.1% | 8.7% |
| ค้นใบซ้ำ: person | 21849 | 1673 | 41.6% | 3.3% | 0.9% | 45.9% | 18.1% | 11.3% |
| ไม่ผ่าน second_appraisal | 7800 | 2292 | 14.8% | 4.5% | 6.7% | 24.4% | 13.2% | 3.2% |
| ลงพื้นที่: ผู้กู้ไม่ใช่ผู้ใช้จริง | 5750 | 906 | 10.9% | 1.8% | 3.0% | 60.8% | 13.0% | 5.8% |
| ค้นใบซ้ำ: collateral | 11796 | 1112 | 22.5% | 2.2% | 1.1% | 37.2% | 9.8% | 9.4% |
| เจ้าของเดิมไม่ยืนยันการขาย | 5491 | 1438 | 10.4% | 2.8% | 5.8% | 27.0% | 9.1% | 3.6% |
| ยืนยันนายจ้างไม่ได้ | 5069 | 1481 | 9.7% | 2.9% | 5.5% | 21.1% | 7.4% | 3.2% |
| ไม่ผ่าน income_crosscheck | 4412 | 772 | 8.4% | 1.5% | 4.0% | 31.2% | 5.7% | 5.3% |
| ลงพื้นที่: ไม่พบหลักประกัน | 2997 | 870 | 5.7% | 1.7% | 4.9% | 21.0% | 4.3% | 3.3% |
| ราคาประเมินสูงกว่าราคากลาง 25% | 1951 | 640 | 3.7% | 1.3% | 5.4% | 28.0% | 4.2% | 2.9% |
| ตัวตนไม่ตรง | 2537 | 252 | 4.8% | 0.5% | 1.3% | 54.4% | 3.2% | 9.0% |

## ตามลักษณะใบสมัคร

| dimension | value | fraud_n | fraud_rate | honest_n | honest_rate | honest_low | honest_high |
|---|---|---|---|---|---|---|---|
| หลักประกัน | car | 13474 | 13.2% | 8468 | 8.2% | 7.2% | 9.9% |
| หลักประกัน | farm_vehicle | 8428 | 13.2% | 4441 | 8.6% | 8.3% | 9.0% |
| หลักประกัน | housing | 5158 | 12.4% | 4168 | 4.7% | 3.9% | 6.5% |
| หลักประกัน | land | 6158 | 14.4% | 5827 | 4.0% | 3.5% | 4.9% |
| หลักประกัน | motorcycle | 21297 | 15.3% | 14541 | 9.5% | 8.2% | 10.7% |
| หลักประกัน | pickup | 21184 | 14.4% | 13569 | 7.2% | 6.6% | 8.5% |
| หลักประกัน | truck_10w | 6003 | 9.5% | 3274 | 11.7% | 9.0% | 15.4% |
| อาชีพ | business_owner | 13884 | 16.7% | 11151 | 7.6% | 6.6% | 8.1% |
| อาชีพ | daily_wage | 7244 | 12.2% | 4270 | 5.7% | 5.0% | 6.5% |
| อาชีพ | driver | 7513 | 14.0% | 5367 | 7.3% | 7.2% | 7.4% |
| อาชีพ | farmer | 10741 | 14.0% | 7060 | 6.7% | 5.9% | 7.6% |
| อาชีพ | freelance | 7687 | 14.9% | 5550 | 7.4% | 6.2% | 8.7% |
| อาชีพ | government | 5998 | 18.5% | 5169 | 7.4% | 7.0% | 7.9% |
| อาชีพ | salaried | 28635 | 11.4% | 15721 | 9.5% | 8.8% | 9.9% |
| สาขา | BKK01 | 13517 | 14.2% | 9313 | 8.1% | 7.5% | 8.9% |
| สาขา | BKK02 | 13587 | 14.0% | 9412 | 8.1% | 7.5% | 9.0% |
| สาขา | CNX01 | 13515 | 13.3% | 8798 | 8.1% | 7.5% | 8.6% |
| สาขา | NMA01 | 13803 | 13.9% | 9148 | 7.0% | 6.8% | 7.5% |
| สาขา | SKA01 | 13617 | 14.5% | 9092 | 7.2% | 5.7% | 8.0% |
| สาขา | UBN01 | 13663 | 12.8% | 8525 | 8.6% | 6.6% | 10.0% |
| ช่องทาง | branch | 43125 | 13.6% | 36216 | 7.8% | 7.5% | 8.2% |
| ช่องทาง | online | 38577 | 14.0% | 18072 | 7.8% | 7.6% | 8.2% |
| วงเงินที่ขอ | (0.0, 20000.0] | 18317 | 15.2% | 13019 | 9.2% | 7.8% | 10.4% |
| วงเงินที่ขอ | (20000.0, 50000.0] | 10197 | 11.9% | 7363 | 6.0% | 5.3% | 7.0% |
| วงเงินที่ขอ | (50000.0, 100000.0] | 18516 | 15.0% | 12567 | 7.0% | 6.9% | 7.2% |
| วงเงินที่ขอ | (100000.0, 200000.0] | 20262 | 13.6% | 12679 | 7.5% | 7.2% | 7.8% |
| วงเงินที่ขอ | (200000.0, 500000.0] | 11853 | 12.5% | 7279 | 8.5% | 7.7% | 10.4% |
| วงเงินที่ขอ | (500000.0, 1000000000.0] | 2557 | 10.1% | 1381 | 9.8% | 6.8% | 14.2% |
| อายุ | (0, 30] | 11712 | 14.1% | 8096 | 8.4% | 7.5% | 8.7% |
| อายุ | (30, 40] | 24517 | 13.5% | 16238 | 7.7% | 7.4% | 8.0% |
| อายุ | (40, 50] | 27432 | 13.9% | 18264 | 7.8% | 6.9% | 8.5% |
| อายุ | (50, 60] | 14118 | 14.3% | 9434 | 7.8% | 7.4% | 8.2% |
| อายุ | (60, 99] | 3923 | 12.6% | 2256 | 6.8% | 4.4% | 8.3% |
| อายุงาน (เดือน) | (0.0, 12.0] | 16943 | 9.0% | 4956 | 12.9% | 11.7% | 14.5% |
| อายุงาน (เดือน) | (12.0, 24.0] | 20963 | 14.5% | 11003 | 7.2% | 6.7% | 7.9% |
| อายุงาน (เดือน) | (24.0, 48.0] | 19119 | 15.4% | 15752 | 7.2% | 6.8% | 7.4% |
| อายุงาน (เดือน) | (48.0, 96.0] | 15008 | 15.1% | 13485 | 7.3% | 6.7% | 8.1% |
| อายุงาน (เดือน) | (96.0, 10000.0] | 9669 | 15.6% | 9092 | 7.5% | 7.1% | 7.7% |
| รายได้ที่แจ้ง | (0.0, 12000.0] | 12929 | 8.1% | 5365 | 4.7% | 4.1% | 5.1% |
| รายได้ที่แจ้ง | (12000.0, 20000.0] | 22345 | 16.9% | 18321 | 6.7% | 6.6% | 7.0% |
| รายได้ที่แจ้ง | (20000.0, 30000.0] | 19569 | 16.1% | 14964 | 8.1% | 7.5% | 8.8% |
| รายได้ที่แจ้ง | (30000.0, 50000.0] | 16619 | 14.0% | 10872 | 9.6% | 9.2% | 10.3% |
| รายได้ที่แจ้ง | (50000.0, 1000000000.0] | 10240 | 9.5% | 4766 | 10.8% | 9.1% | 13.0% |
| LTV | (0.0, 0.2] | 15186 | 11.1% | 12635 | 4.2% | 3.8% | 4.4% |
| LTV | (0.2, 0.4] | 22442 | 14.1% | 14846 | 8.6% | 8.4% | 8.9% |
| LTV | (0.4, 0.5] | 17420 | 16.4% | 12258 | 10.1% | 8.6% | 10.8% |
| LTV | (0.5, 0.6] | 15894 | 17.6% | 9871 | 9.5% | 7.6% | 10.4% |
| LTV | (0.6, 0.7] | 7363 | 10.5% | 3973 | 6.8% | 5.3% | 9.6% |
| LTV | (0.7, 99.0] | 3397 | 0.0% | 705 | 0.0% | 0.0% | 0.0% |
| DSR | (0.0, 0.2] | 21355 | 17.7% | 17598 | 8.8% | 8.1% | 9.6% |
| DSR | (0.2, 0.3] | 9777 | 19.6% | 12005 | 5.9% | 5.6% | 6.3% |
| DSR | (0.3, 0.4] | 14289 | 17.4% | 10593 | 8.3% | 7.8% | 8.6% |
| DSR | (0.4, 0.5] | 13229 | 14.5% | 8073 | 8.4% | 7.8% | 9.1% |
| DSR | (0.5, 0.6] | 9834 | 10.9% | 4724 | 7.9% | 7.2% | 8.5% |
| DSR | (0.6, 99.0] | 13218 | 0.8% | 1295 | 4.4% | 2.8% | 6.5% |
| คะแนนแก้ไขเอกสาร | (0.0, 0.3] | 34105 | 15.6% | 26915 | 6.1% | 5.5% | 6.7% |
| คะแนนแก้ไขเอกสาร | (0.3, 0.4] | 26199 | 14.3% | 18396 | 7.4% | 6.9% | 7.7% |
| คะแนนแก้ไขเอกสาร | (0.4, 0.5] | 12677 | 12.6% | 7123 | 10.4% | 10.2% | 10.7% |
| คะแนนแก้ไขเอกสาร | (0.5, 0.6] | 5079 | 8.5% | 1623 | 25.1% | 22.4% | 28.3% |
| คะแนนแก้ไขเอกสาร | (0.6, 1.0] | 3642 | 4.5% | 231 | 39.8% | 31.0% | 50.0% |

## ตามเวลา (แบ่ง 10 ช่วง รวมช่วงเรียนรู้)

| block | fraud_approved | false_alarm | noise_reject | threshold |
|---|---|---|---|---|
| 1 | 17.6% | 9.1% | 6.0% | 0.5 |
| 2 | 17.2% | 9.1% | 6.8% | 0.439 |
| 3 | 15.2% | 8.9% | 7.1% | 0.506 |
| 4 | 13.5% | 7.5% | 7.5% | 0.623 |
| 5 | 14.3% | 8.0% | 6.3% | 0.617 |
| 6 | 15.3% | 7.6% | 5.9% | 0.557 |
| 7 | 15.1% | 7.5% | 6.1% | 0.494 |
| 8 | 13.1% | 8.6% | 6.2% | 0.488 |
| 9 | 13.3% | 7.3% | 7.2% | 0.535 |
| 10 | 12.7% | 8.2% | 6.8% | 0.571 |
