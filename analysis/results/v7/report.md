# ผลวิเคราะห์ 3 แกน

ข้อมูลสังเคราะห์ 4 ชุดสุ่ม 99,504 ใบ ตัดช่วงแรก 50% ที่ agent กำลังเรียนรู้ออก ในวงเล็บคือช่วงระหว่างชุดสุ่ม

- ทุจริตที่ผ่าน: 14.0% (13.5%-14.5%) ของใบทุจริต
- สุจริตที่ถูกสงสัย: 4.5% (4.2%-4.8%) ของคนสุจริตที่ผ่านเกณฑ์
- สุจริตที่ตกเกณฑ์เพราะค่าที่วัดคลาดเคลื่อน (ไม่ได้ถูกสงสัย): 1.8% (1.6%-1.9%)
- ในทุจริตที่ผ่าน 13.6% กู้ยอดเดิมได้อยู่แล้วถ้าพูดความจริง

## แกน 1 และ 2: วิธีทุจริต

| type | n | rate | low | high | rate_alone | blocked_for_right_reason |
|---|---|---|---|---|---|---|
| strategic_default | 26562 | 15.3% | 14.7% | 16.2% | 47.2% | 12.9% |
| appraiser_collusion | 5254 | 13.8% | 7.4% | 15.6% | 50.9% | 39.9% |
| staged_income | 12123 | 13.0% | 11.1% | 14.6% | 42.6% | 20.3% |
| condition_misrepresentation | 11632 | 12.7% | 11.6% | 14.1% | 45.7% | 34.2% |
| double_pledge | 20690 | 8.5% | 8.2% | 9.1% | 22.6% | 59.5% |
| employer_collusion | 3365 | 8.1% | 7.1% | 9.4% | 28.3% | 36.3% |
| loan_stacking | 17570 | 7.1% | 5.8% | 7.7% | 18.5% | 56.6% |
| nominee_borrower | 6713 | 5.9% | 5.1% | 7.5% | 26.8% | 69.1% |
| collateral_overvaluation | 2709 | 5.8% | 1.8% | 9.2% | 29.5% | 73.6% |
| document_forgery | 4135 | 5.7% | 4.6% | 7.1% | 22.0% | 79.6% |
| income_inflation | 2801 | 4.7% | 4.4% | 5.0% | 11.0% | 74.5% |
| vehicle_ring | 4709 | 4.5% | 3.6% | 5.0% | 18.0% | 77.0% |
| debt_concealment | 2442 | 2.4% | 1.2% | 3.6% | 7.8% | 65.5% |
| occupation_fabrication | 2377 | 1.9% | 1.4% | 2.8% | 0.0% | 82.2% |
| ownership_fraud | 2320 | 1.6% | 1.2% | 2.1% | 9.5% | 91.6% |
| identity_misuse | 2346 | 1.1% | 0.7% | 1.7% | 6.2% | 94.9% |

## ด่านที่ควรจับได้

| type | check | state | share_of_type | rate | share_of_approved |
|---|---|---|---|---|---|
| appraiser_collusion | second_appraisal | not_run | 8.7% | 36.8% | 14.4% |
| appraiser_collusion | second_appraisal | pass | 56.2% | 29.1% | 73.3% |
| appraiser_collusion | second_appraisal | inconclusive | 0.5% | 33.3% | 0.8% |
| appraiser_collusion | second_appraisal | fail | 34.5% | 7.4% | 11.5% |
| collateral_overvaluation | second_appraisal | not_run | 3.7% | 32.6% | 9.6% |
| collateral_overvaluation | second_appraisal | pass | 36.7% | 26.7% | 77.6% |
| collateral_overvaluation | second_appraisal | inconclusive | 0.5% | 0.0% | 0.0% |
| collateral_overvaluation | second_appraisal | fail | 59.1% | 2.7% | 12.8% |
| condition_misrepresentation | second_appraisal | not_run | 11.3% | 29.0% | 17.2% |
| condition_misrepresentation | second_appraisal | pass | 59.1% | 22.6% | 69.6% |
| condition_misrepresentation | second_appraisal | inconclusive | 0.5% | 30.9% | 0.9% |
| condition_misrepresentation | second_appraisal | fail | 29.0% | 8.2% | 12.3% |
| debt_concealment | credit_bureau | not_run | 0.0% | - | 0.0% |
| debt_concealment | credit_bureau | pass | 100.0% | 9.6% | 100.0% |
| debt_concealment | credit_bureau | inconclusive | 0.0% | - | 0.0% |
| debt_concealment | credit_bureau | fail | 0.0% | - | 0.0% |
| document_forgery | income_issuer_check | not_run | 0.0% | - | 0.0% |
| document_forgery | income_issuer_check | pass | 25.7% | 15.0% | 44.9% |
| document_forgery | income_issuer_check | inconclusive | 1.3% | 30.6% | 4.7% |
| document_forgery | income_issuer_check | fail | 73.0% | 5.9% | 50.4% |
| double_pledge | internal_duplicate_search | not_run | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | pass | 29.2% | 39.3% | 95.3% |
| double_pledge | internal_duplicate_search | inconclusive | 0.0% | - | 0.0% |
| double_pledge | internal_duplicate_search | fail | 70.8% | 0.8% | 4.7% |
| employer_collusion | income_crosscheck | not_run | 0.0% | - | 0.0% |
| employer_collusion | income_crosscheck | pass | 74.4% | 15.7% | 95.3% |
| employer_collusion | income_crosscheck | inconclusive | 0.2% | 40.0% | 0.7% |
| employer_collusion | income_crosscheck | fail | 25.4% | 1.9% | 4.0% |
| identity_misuse | identity_check | not_run | 0.0% | - | 0.0% |
| identity_misuse | identity_check | pass | 8.5% | 14.5% | 76.9% |
| identity_misuse | identity_check | inconclusive | 0.1% | 50.0% | 3.9% |
| identity_misuse | identity_check | fail | 91.3% | 0.3% | 19.2% |
| identity_misuse | employer_callback | not_run | 0.0% | - | 0.0% |
| identity_misuse | employer_callback | pass | 20.1% | 2.8% | 34.6% |
| identity_misuse | employer_callback | inconclusive | 0.4% | 0.0% | 0.0% |
| identity_misuse | employer_callback | fail | 79.6% | 1.3% | 65.4% |
| income_inflation | income_crosscheck | not_run | 0.0% | - | 0.0% |
| income_inflation | income_crosscheck | pass | 47.5% | 17.2% | 97.0% |
| income_inflation | income_crosscheck | inconclusive | 0.1% | 0.0% | 0.0% |
| income_inflation | income_crosscheck | fail | 52.4% | 0.5% | 3.0% |
| income_inflation | income_issuer_check | not_run | 0.0% | - | 0.0% |
| income_inflation | income_issuer_check | pass | 89.5% | 8.9% | 94.7% |
| income_inflation | income_issuer_check | inconclusive | 2.1% | 15.6% | 3.8% |
| income_inflation | income_issuer_check | fail | 8.5% | 1.5% | 1.5% |
| loan_stacking | internal_duplicate_search | not_run | 0.0% | - | 0.0% |
| loan_stacking | internal_duplicate_search | pass | 27.2% | 34.2% | 92.0% |
| loan_stacking | internal_duplicate_search | inconclusive | 0.0% | - | 0.0% |
| loan_stacking | internal_duplicate_search | fail | 72.8% | 1.1% | 8.0% |
| nominee_borrower | field_visit | not_run | 9.5% | 39.8% | 45.2% |
| nominee_borrower | field_visit | pass | 7.9% | 26.1% | 24.8% |
| nominee_borrower | field_visit | inconclusive | 1.2% | 28.6% | 4.0% |
| nominee_borrower | field_visit | fail | 81.4% | 2.7% | 26.0% |
| occupation_fabrication | employer_callback | not_run | 0.0% | - | 0.0% |
| occupation_fabrication | employer_callback | pass | 33.4% | 8.5% | 89.1% |
| occupation_fabrication | employer_callback | inconclusive | 0.8% | 0.0% | 0.0% |
| occupation_fabrication | employer_callback | fail | 65.8% | 0.5% | 10.9% |
| occupation_fabrication | income_issuer_check | not_run | 0.0% | - | 0.0% |
| occupation_fabrication | income_issuer_check | pass | 86.9% | 3.1% | 84.8% |
| occupation_fabrication | income_issuer_check | inconclusive | 2.4% | 2.9% | 2.2% |
| occupation_fabrication | income_issuer_check | fail | 10.8% | 3.9% | 13.0% |
| ownership_fraud | registry_lookup | not_run | 0.0% | - | 0.0% |
| ownership_fraud | registry_lookup | pass | 9.3% | 10.0% | 36.1% |
| ownership_fraud | registry_lookup | inconclusive | 0.1% | 0.0% | 0.0% |
| ownership_fraud | registry_lookup | fail | 90.6% | 1.8% | 63.9% |
| ownership_fraud | field_visit | not_run | 3.0% | 2.4% | 2.8% |
| ownership_fraud | field_visit | pass | 41.0% | 5.4% | 86.1% |
| ownership_fraud | field_visit | inconclusive | 1.5% | 0.0% | 0.0% |
| ownership_fraud | field_visit | fail | 54.5% | 0.5% | 11.1% |
| staged_income | income_crosscheck | not_run | 0.0% | - | 0.0% |
| staged_income | income_crosscheck | pass | 85.4% | 19.5% | 96.6% |
| staged_income | income_crosscheck | inconclusive | 0.4% | 30.3% | 0.6% |
| staged_income | income_crosscheck | fail | 14.3% | 3.4% | 2.8% |
| vehicle_ring | previous_owner_check | not_run | 0.0% | - | 0.0% |
| vehicle_ring | previous_owner_check | pass | 50.5% | 10.7% | 78.5% |
| vehicle_ring | previous_owner_check | inconclusive | 1.6% | 4.2% | 0.9% |
| vehicle_ring | previous_owner_check | fail | 47.9% | 3.0% | 20.6% |
| vehicle_ring | registry_lookup | not_run | 0.0% | - | 0.0% |
| vehicle_ring | registry_lookup | pass | 87.6% | 7.8% | 99.5% |
| vehicle_ring | registry_lookup | inconclusive | 0.2% | 0.0% | 0.0% |
| vehicle_ring | registry_lookup | fail | 12.2% | 0.3% | 0.5% |
| vehicle_ring | field_visit | not_run | 5.3% | 19.4% | 14.9% |
| vehicle_ring | field_visit | pass | 67.1% | 7.6% | 74.3% |
| vehicle_ring | field_visit | inconclusive | 1.4% | 14.3% | 2.8% |
| vehicle_ring | field_visit | fail | 26.2% | 2.1% | 7.9% |

## จำนวนเรื่องที่โกหกต่อใบ

| lies | n | rate | low | high |
|---|---|---|---|---|
| 1 | 9126 | 33.9% | 32.1% | 35.4% |
| 2 | 16797 | 15.5% | 14.8% | 16.0% |
| 3 | 13538 | 7.3% | 6.4% | 8.6% |
| 4 | 7806 | 3.1% | 2.8% | 3.3% |
| 5 | 1880 | 1.8% | 1.1% | 2.3% |
| 6 | 610 | 0.0% | 0.0% | 0.0% |

## แกน 3: สัญญาณที่ทำให้คนสุจริตโดนสงสัย

| signal | n_fraud | n_honest | seen_in_fraud | seen_in_honest | fraud_still_approved | honest_wrongly_refused | share_of_false_alarms | true_if_1pct_fraud |
|---|---|---|---|---|---|---|---|---|
| ค้นใบซ้ำ: contact | 15550 | 1705 | 45.0% | 4.9% | 1.2% | 24.1% | 25.7% | 8.5% |
| ค้นใบซ้ำ: person | 15244 | 1229 | 44.1% | 3.5% | 1.1% | 32.1% | 24.7% | 11.3% |
| ไม่ผ่าน second_appraisal | 4956 | 2045 | 14.3% | 5.8% | 9.0% | 16.1% | 20.7% | 2.4% |
| ลงพื้นที่: ผู้กู้ไม่ใช่ผู้ใช้จริง | 4352 | 570 | 12.6% | 1.6% | 2.5% | 50.2% | 17.9% | 7.2% |
| ผู้ออกไม่ยืนยันเอกสารรายได้ | 2647 | 692 | 7.7% | 2.0% | 5.8% | 30.6% | 13.3% | 3.8% |
| เอกสาร: สัญญาณแก้ไข | 4078 | 2829 | 11.8% | 8.1% | 13.9% | 7.5% | 13.3% | 1.5% |
| ค้นใบซ้ำ: collateral | 8500 | 758 | 24.6% | 2.2% | 1.0% | 26.8% | 12.7% | 10.3% |
| เจ้าของเดิมไม่ยืนยันการขาย | 2994 | 1050 | 8.7% | 3.0% | 4.6% | 11.7% | 7.7% | 2.8% |
| ราคาประเมินสูงกว่าราคากลาง 25% | 1124 | 562 | 3.2% | 1.6% | 7.1% | 19.2% | 6.8% | 2.0% |
| ตัวตนไม่ตรง | 1644 | 188 | 4.8% | 0.5% | 0.4% | 54.3% | 6.4% | 8.2% |
| ยืนยันนายจ้างไม่ได้ | 3128 | 975 | 9.0% | 2.8% | 6.1% | 9.2% | 5.7% | 3.2% |
| ไม่ผ่าน income_crosscheck | 2753 | 556 | 8.0% | 1.6% | 3.1% | 15.8% | 5.5% | 4.8% |

## ตามลักษณะใบสมัคร

| dimension | value | fraud_n | fraud_rate | honest_n | honest_rate | honest_low | honest_high |
|---|---|---|---|---|---|---|---|
| หลักประกัน | car | 8650 | 14.8% | 5553 | 4.3% | 3.0% | 5.9% |
| หลักประกัน | farm_vehicle | 3875 | 11.5% | 3051 | 4.1% | 3.4% | 5.3% |
| หลักประกัน | housing | 3092 | 13.1% | 2794 | 2.2% | 1.7% | 2.8% |
| หลักประกัน | land | 4123 | 14.8% | 3849 | 2.3% | 1.4% | 3.2% |
| หลักประกัน | motorcycle | 15293 | 15.5% | 9461 | 6.1% | 5.9% | 6.5% |
| หลักประกัน | pickup | 11505 | 13.0% | 8829 | 4.1% | 3.8% | 4.7% |
| หลักประกัน | truck_10w | 3219 | 11.4% | 2127 | 6.4% | 5.6% | 7.0% |
| อาชีพ | business_owner | 8570 | 16.6% | 7305 | 4.3% | 3.9% | 5.1% |
| อาชีพ | daily_wage | 4680 | 12.1% | 2942 | 3.8% | 2.9% | 4.7% |
| อาชีพ | driver | 4790 | 12.9% | 3596 | 4.8% | 3.5% | 5.7% |
| อาชีพ | farmer | 6102 | 14.0% | 4747 | 3.7% | 3.2% | 4.2% |
| อาชีพ | freelance | 4682 | 15.4% | 3692 | 3.7% | 3.2% | 4.4% |
| อาชีพ | government | 3835 | 19.1% | 3368 | 4.6% | 4.2% | 5.3% |
| อาชีพ | salaried | 17098 | 12.0% | 10014 | 5.3% | 4.8% | 5.7% |
| สาขา | BKK01 | 8298 | 14.2% | 6020 | 4.5% | 3.4% | 5.7% |
| สาขา | BKK02 | 8297 | 14.0% | 6070 | 4.5% | 3.5% | 5.8% |
| สาขา | CNX01 | 8414 | 12.9% | 5811 | 4.6% | 4.0% | 5.3% |
| สาขา | NMA01 | 8207 | 14.8% | 5985 | 4.0% | 3.5% | 4.6% |
| สาขา | SKA01 | 8198 | 14.7% | 6136 | 4.1% | 3.7% | 4.5% |
| สาขา | UBN01 | 8343 | 13.5% | 5642 | 5.1% | 4.7% | 5.4% |
| ช่องทาง | branch | 26536 | 13.3% | 23801 | 4.4% | 4.2% | 4.7% |
| ช่องทาง | online | 23221 | 14.8% | 11863 | 4.5% | 3.7% | 5.1% |
| วงเงินที่ขอ | (0.0, 20000.0] | 12784 | 15.5% | 8328 | 6.0% | 5.6% | 6.3% |
| วงเงินที่ขอ | (20000.0, 50000.0] | 5894 | 12.8% | 4782 | 3.7% | 2.9% | 5.1% |
| วงเงินที่ขอ | (50000.0, 100000.0] | 10173 | 14.5% | 8021 | 3.6% | 2.8% | 4.1% |
| วงเงินที่ขอ | (100000.0, 200000.0] | 11871 | 13.7% | 8501 | 4.1% | 3.8% | 4.4% |
| วงเงินที่ขอ | (200000.0, 500000.0] | 7415 | 12.8% | 5056 | 4.6% | 3.7% | 5.3% |
| วงเงินที่ขอ | (500000.0, 1000000000.0] | 1620 | 11.4% | 976 | 5.3% | 4.0% | 6.8% |
| อายุ | (0, 30] | 7275 | 14.5% | 5258 | 4.6% | 4.2% | 5.0% |
| อายุ | (30, 40] | 14678 | 14.0% | 10836 | 4.5% | 4.2% | 5.0% |
| อายุ | (40, 50] | 16864 | 14.2% | 11980 | 4.4% | 4.0% | 4.6% |
| อายุ | (50, 60] | 8500 | 13.9% | 6183 | 4.5% | 4.0% | 4.9% |
| อายุ | (60, 99] | 2440 | 11.3% | 1407 | 4.5% | 3.3% | 5.8% |
| อายุงาน (เดือน) | (0.0, 12.0] | 9700 | 8.8% | 3217 | 9.4% | 8.2% | 12.1% |
| อายุงาน (เดือน) | (12.0, 24.0] | 12985 | 15.3% | 7159 | 4.1% | 3.5% | 4.4% |
| อายุงาน (เดือน) | (24.0, 48.0] | 12101 | 15.2% | 10321 | 3.9% | 3.6% | 4.3% |
| อายุงาน (เดือน) | (48.0, 96.0] | 9193 | 15.3% | 8992 | 3.9% | 3.3% | 4.3% |
| อายุงาน (เดือน) | (96.0, 10000.0] | 5778 | 15.4% | 5975 | 4.1% | 3.5% | 4.8% |
| รายได้ที่แจ้ง | (0.0, 12000.0] | 6769 | 8.7% | 3258 | 3.1% | 2.7% | 3.5% |
| รายได้ที่แจ้ง | (12000.0, 20000.0] | 13785 | 16.2% | 11835 | 3.8% | 3.4% | 4.4% |
| รายได้ที่แจ้ง | (20000.0, 30000.0] | 12707 | 14.8% | 9923 | 4.5% | 4.4% | 4.7% |
| รายได้ที่แจ้ง | (30000.0, 50000.0] | 10518 | 14.9% | 7320 | 5.1% | 5.0% | 5.4% |
| รายได้ที่แจ้ง | (50000.0, 1000000000.0] | 5978 | 11.5% | 3328 | 6.5% | 5.1% | 7.3% |
| LTV | (0.0, 0.2] | 9071 | 10.9% | 8205 | 2.2% | 1.6% | 2.6% |
| LTV | (0.2, 0.4] | 13079 | 13.9% | 9967 | 4.6% | 4.2% | 5.1% |
| LTV | (0.4, 0.5] | 11244 | 14.7% | 8146 | 5.9% | 5.4% | 6.2% |
| LTV | (0.5, 0.6] | 11959 | 15.8% | 7076 | 5.2% | 4.9% | 6.0% |
| LTV | (0.6, 0.7] | 4343 | 14.1% | 2270 | 4.9% | 4.3% | 5.4% |
| LTV | (0.7, 99.0] | 61 | 0.0% | 0 | - | - | - |
| DSR | (0.0, 0.2] | 14586 | 17.3% | 11814 | 5.3% | 5.0% | 5.8% |
| DSR | (0.2, 0.3] | 6471 | 17.8% | 7859 | 3.3% | 2.9% | 3.5% |
| DSR | (0.3, 0.4] | 8755 | 15.7% | 7063 | 4.2% | 3.3% | 4.9% |
| DSR | (0.4, 0.5] | 7773 | 14.6% | 5112 | 5.2% | 4.3% | 6.0% |
| DSR | (0.5, 0.6] | 7545 | 9.4% | 3379 | 3.5% | 3.0% | 3.9% |
| DSR | (0.6, 99.0] | 4627 | 1.8% | 437 | 7.1% | 5.6% | 8.3% |
| คะแนนแก้ไขเอกสาร | (0.0, 0.3] | 22933 | 15.0% | 17670 | 4.1% | 3.7% | 4.7% |
| คะแนนแก้ไขเอกสาร | (0.3, 0.4] | 16445 | 14.1% | 12007 | 4.4% | 4.3% | 4.7% |
| คะแนนแก้ไขเอกสาร | (0.4, 0.5] | 7096 | 13.4% | 4738 | 5.0% | 4.7% | 5.5% |
| คะแนนแก้ไขเอกสาร | (0.5, 0.6] | 2136 | 9.7% | 1094 | 8.2% | 6.8% | 10.6% |
| คะแนนแก้ไขเอกสาร | (0.6, 1.0] | 1147 | 4.5% | 155 | 11.0% | 4.4% | 16.1% |

## ตามเวลา (แบ่ง 10 ช่วง รวมช่วงเรียนรู้)

| block | fraud_approved | false_alarm | noise_reject | threshold |
|---|---|---|---|---|
| 1 | 16.3% | 5.0% | 1.2% | 0.649 |
| 2 | 15.9% | 4.0% | 1.1% | 0.687 |
| 3 | 13.8% | 4.2% | 1.7% | 0.685 |
| 4 | 13.8% | 4.2% | 2.0% | 0.678 |
| 5 | 12.8% | 4.7% | 2.1% | 0.708 |
| 6 | 12.3% | 6.1% | 2.3% | 0.652 |
| 7 | 13.9% | 4.5% | 1.5% | 0.714 |
| 8 | 14.4% | 4.7% | 2.1% | 0.719 |
| 9 | 14.5% | 3.7% | 1.7% | 0.722 |
| 10 | 15.3% | 3.8% | 1.5% | 0.689 |
