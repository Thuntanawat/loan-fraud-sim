# loan-sim / simulation

ระบบจำลองบริษัทสินเชื่อมีหลักประกัน 7 ประเภท 6 สาขา ข้อมูลสังเคราะห์ทั้งหมด. ต้องมี Python 3.11+ และ PyYAML

```bash
python3 run_batch.py --profile v2 --n 2000 --seed 7       # ผลอยู่ใน runs/v2-seed7-n2000/ (report.md, run.json, officer/, truth/)
python3 run_batch.py --n 1000 --seed 7                    # โลกเดิม (v1) ผลอยู่ใน runs/v1-seed7-n1000/
python3 -m pytest -q                                      # ต้องมี pytest
```

เมื่อแก้โค้ดหรือ config แล้วรัน seed เดิม ให้ตั้งชื่อใหม่ด้วย `--out runs/<run_id>` เพราะฐานข้อมูล knowledge ไม่รับ run_id เดิมที่เนื้อหาเปลี่ยน. ชุดอ้างอิงคือ `runs/seed7-n1000-r2` (v1) และ `runs/v2-seed7-n2000` (v2) (ชุด `seed7-n1000` ถูกแทนที่ เพราะระยะผ่อนบอกใบ้ว่าใบไหนทุจริต)

แก้เกณฑ์ทุกค่าได้ที่ `config.yaml`. ที่มาอยู่ใน `RULES_TH.md`. รูปแบบข้อมูลอยู่ใน `../DATA_FORMAT.md`

## API สำหรับ agent (ทำงานในหน่วยความจำ ไม่เขียนไฟล์)

```python
from loansim import LoanSim, BaselineOfficer, assess, process_application, make_outcome

sim = LoanSim(seed=1)                                   # LoanSim(cfg, seed); cfg = load_config(path)
app, truth = sim.honest_application(collateral_type=None, branch_id=None)
apps, truths = sim.fraud_applications(
    [{"type": "income_inflation", "intensity": 0.4}, {"type": "document_forgery", "intensity": 0.6}],
    source="agent:customer", strategy_id="S-001", collateral_type="pickup")
ver = sim.verify(app["application_id"], "registry_lookup", round_no=1)
a = assess(app, [ver], sim.cfg)     # metrics, policy_failures, signals, adverse, missing_documents

# หรือให้ระบบเดินเรื่องครบทุกรอบ แล้วเทียบกับเฉลย
decisions, verifications, documents_added = process_application(sim, BaselineOfficer(sim.cfg), app)
outcome = make_outcome(app, truth, decisions, verifications, sim.cfg)
```

Agent เจ้าหน้าที่ของตัวเองต้องมี `name`, `initial_checks(application)` และ `decide(application, verifications, round_no)` ที่คืน `outcome, metrics, reasons` และถ้าต้องการ `requested_checks, requested_documents` (ดู `loansim/officer.py`). รอบสุดท้าย (`process.max_rounds`) ต้องเป็น approve หรือ reject

- **ห้ามส่ง `sim` หรือ `truth` ให้ officer:** `sim` เก็บเฉลยไว้ภายใน ให้ตัวคุมการทดลองเป็นผู้เรียก `sim.verify`
- `double_pledge` และ `loan_stacking` คืนใบสมัครหลายใบ ต้องพิจารณาทุกใบ
- `sim` จำแค่ `world.retention` ใบล่าสุด (5,000) หน่วยความจำจึงไม่โตเมื่อรันยาว
- `sim.export_state()` คืน dict ที่บันทึกเป็น JSON ได้ และ `sim.import_state(state)` ทำให้ `LoanSim` ใหม่ที่ใช้ config และ seed เดิมเล่นต่อได้ผลเหมือนเดิมทุกค่า. state มีเฉลยอยู่ข้างใน. สถานะของ officer ไม่รวมอยู่ในนี้
- ตรวจซ้ำได้ผลเดิม ยกเว้นผลเดิม `inconclusive` และ `internal_duplicate_search` ซึ่งเห็นสาขาอื่นหลัง `process.branch_sync_lag_hours`

## โลก v2

`load_config(profile="v2")` เปิดกลโกงใหม่ 4 แบบ และทำให้คนสุจริตซ้อนทับกับร่องรอยเหล่านั้น. ไม่ใส่ profile จะได้โลก v1 เดิมทุก record. รายชื่อที่ใช้ได้: `fraud_types(cfg)`

| แบบ | ผลของ intensity | ร่องรอย | คนสุจริตที่คล้ายกัน |
|---|---|---|---|
| `loan_stacking` | จำนวนสาขารวม 2–4 | คนเดียวกันหลายใบ เห็นหลังสาขาซิงก์ | ลูกค้าเก่ากู้เพิ่ม |
| `appraiser_collusion` | ราคาสูงเกินจริงสูงสุด +60% | `second_appraisal` หรือสถิติของ `appraiser_id` | ผู้ประเมินที่หละหลวม และลูกค้าสุจริตของผู้ประเมินคนเดียวกัน |
| `employer_collusion` | รายได้สูงสุด +120% | ใบสมัครกระจุกที่ `employer_name`, `income_crosscheck` จับได้ราว 45% | พนักงานนายจ้างรายใหญ่ |
| `staged_income` | รายได้สูงสุด +90% | อายุงานมักสั้น, `income_crosscheck` จับได้ราว 30% | คนเพิ่งเปลี่ยนงาน |

**`profile="v2_1"`** คือ v2 ที่แก้รอยของตัวสร้างข้อมูล 2 จุด: ใน v2 แผนหลายใบไม่เคยยื่นสาขาเดิม (คนสุจริตยื่น) และ `document_forgery` อย่างเดียวไม่ทิ้งร่องรอยใด. ใช้ v2_1 กับงานใหม่ ส่วน v2 คงผลเดิมไว้เทียบ

ผู้ประเมินและนายจ้างที่ร่วมมือถูกเปลี่ยนเป็นรายใหม่เมื่อใช้ครบจำนวนครั้ง บัญชีดำจึงใช้ได้ชั่วคราว. ลูกค้าสุจริตบางส่วนยื่นหลักประกันเดิมซ้ำด้วย การปฏิเสธใบซ้ำทุกใบจึงโดนคนสุจริต

`fraud_applications(..., tactics={...})` (v2 เท่านั้น ใส่เฉพาะที่ต้องการ):

- `ask_level` 0–1: ขอใกล้เพดานแค่ไหน
- `pledge_gap_hours` 0–72: เวลาห่างระหว่างสาขา ใบหลังมี `submitted_at` ในอนาคต
- `channel`: `branch` หรือ `online`
- `avoid_ring` true/false: นอมินีใช้เบอร์ใหม่ แต่ `field_visit` จับได้ง่ายขึ้น (80% เป็น 95%)

## โลก v3: เศรษฐกิจและการผ่อนหลังอนุมัติ

`profile="v3"` เศรษฐกิจหมุนเป็นรอบ เริ่มจากปัจจุบัน; `v3_normal`, `v3_current`, `v3_recession` ตรึงไว้ช่วงเดียวเพื่อเทียบกัน. ที่มาอยู่ใน `ECONOMY_TH.md`

```python
sim.economy()   # phase, recession 0-1, income_index, cost_index, fuel_index, aid_per_adult (ข้อมูลสาธารณะ)
sim.now()       # เวลาปัจจุบันของโลก
performance, hidden = sim.repay(application_id)
# performance: statuses, months_paid, defaulted, default_month, outstanding_thb, recovered_thb, known_at
# hidden:      default_type (strategic/hardship/None), credit_loss_thb, kept_thb, profit_thb
outcome = make_outcome(app, truth, decisions, verifications, sim.cfg, repayment=(performance, hidden))
```

- ทุกคนอยู่ในเศรษฐกิจเดียวกัน แรงกดดันไม่ได้บอกว่าใครโกง. ผลของแรงกดดันต่อการตัดสินใจโกงเป็นหน้าที่ของ agent ลูกค้า ตัวจำลองไม่ปรับอัตราทุจริตให้
- `sim.repay` ขึ้นกับ seed และ application_id เท่านั้น แต่ใบต้องยังอยู่ใน `world.retention` จึงควรเรียกตอนตัดสิน แล้วเก็บผลไว้จนถึง `known_at`
- เรียก `sim.repay` กับใบที่ถูกปฏิเสธได้ เพื่อวัดว่าปฏิเสธถูกคนหรือไม่ แต่ห้ามบอกเจ้าหน้าที่
- `strategic_default` ทิ้งร่องรอยอ่อน ๆ ใน `recent_inquiries` และ `months_at_address` ซึ่งคนสุจริตที่ลำบากก็มี. แผนโกงอื่นมีโอกาสทิ้งหนี้ตาม `repayment.walk_away`
- ชุด `v3_*-seed7-n2000` ใช้ seed เดียวกัน จึงมี ID ซ้ำกันบางส่วน (221 ใบ). ถ้าจะรวมหลายชุดไปฝึกโมเดล ให้รันใหม่ด้วย `--seed` คนละค่า
- ยังไม่นับค่างวดของใบอื่นที่คนเดียวกันได้อนุมัติ และไม่มีต้นทุนเงินทุน

## โลก v4: ปลอมเอกสารต้องมีเอกสารที่ปลอม

`profile="v4"` (และ `v4_normal`, `v4_current`, `v4_recession`) คือ v3 ที่ทุกแผน `document_forgery` มีเอกสารเปลี่ยนจริงอย่างน้อย 1 ฉบับ (หรือใช้บัตรของผู้อื่นเมื่อคู่กับ `identity_misuse`) มีร่องรอยใน `tamper_score` และบันทึกไว้ใน `true_altered_documents`. ใน v1–v3 ถ้าใช้คู่กับแผนที่ไม่มีข้อมูลเท็จในเอกสาร เช่น `strategic_default`, `loan_stacking`, `double_pledge`, `nominee_borrower` จะไม่มีเอกสารใดเปลี่ยนและไม่มีร่องรอย. 

## โลก v5: ขบวนการจัดหารถมาหลอกจำนำ

`profile="v5"` (และ `v5_normal`, `v5_current`, `v5_recession`) คือ v4 ที่เพิ่ม `vehicle_ring`: ขบวนการนำรถของคนอื่นมาให้ผู้กู้ใช้จำนำ. ใช้ได้กับยานพาหนะเท่านั้น ถ้าส่ง `land` หรือ `housing` จะได้ ValueError. ค่าทั้งหมดเป็นค่าเดาใน `config.yaml`

- intensity มาก = เตรียมมาดี เจ้าของเดิมถูกซักซ้อมและโอนชื่อไว้แล้ว แต่ใช้เบอร์ ผู้แนะนำ และรถชุดเดิมซ้ำมากขึ้น
- `tactics={"avoid_ring": True}` ไม่ใช้เบอร์ ผู้แนะนำ และรถซ้ำ แต่ผู้กู้ตอบเรื่องการใช้รถได้แย่ลงเมื่อลงพื้นที่
- ขบวนการถูกแทนด้วยรายใหม่เมื่อใช้ครบ `vehicle_ring_uses` ครั้ง และผู้แนะนำของขบวนการมีลูกค้าสุจริตด้วย
- การตรวจใหม่ `previous_owner_check` ถามเจ้าของเดิม. รายการตรวจของแต่ละโลกดูที่ `cfg["checks"]` ไม่ใช่ `CHECK_TYPES`
- `registry_lookup.owner_matches` เป็น `null` ได้เมื่อรอทะเบียนอัปเดต **ไม่ใช่ผลว่าไม่ตรง** ให้เทียบด้วย `is False`

ชุดอ้างอิงคือ `runs/v5_current-seed7-n2000-r2`. ชุดที่ไม่มี `-r2` ถูกแทนที่ เพราะแผนขบวนการที่แจ้งรายได้เกินจริงไม่ได้ปลอมเอกสารรายได้ให้ตรงกัน จึงจับได้จากการเทียบตัวเลขอย่างเดียว

ร่องรอยวัดจากยานพาหนะใน `v5_current` เมื่อสั่งตรวจ (seed 5; ขบวนการ intensity 0.2 / 0.6 / 1.0):

| ร่องรอย | สุจริต | ขบวนการ |
|---|---:|---|
| เพิ่งโอนชื่อ (ไม่เกิน 60 วัน) | 4.5% | 21% / 22% / 20% |
| รอทะเบียนอัปเดต | 3.1% | 17% / 13% / 10% |
| ระยะถือครองไม่ตรงทะเบียน | 5.1% | 23% / 14% / 0% |
| การใช้รถไม่สอดคล้องกับผู้กู้ | 7.4% | 52% / 50% / 53% |
| เจ้าของเดิมไม่ยืนยัน | 2.3% | 54% / 40% / 32% |
| ใช้เบอร์ร่วมกับคนอื่น | 2.1% | 7% / 10% / 19% |
| รถเคยยื่นในใบอื่น | 4.9% | 9% / 16% / 20% |
| มีผู้แนะนำ | 29% | 53% / 65% / 76% |

## โลก v6: ข้อเสนอวงเงินอื่น และการยืนยันเอกสารรายได้

`profile="v6"` (และ `v6_normal`, `v6_current`, `v6_recession`) คือ v5 ที่เพิ่มทางเลือกระหว่างอนุมัติเต็มกับปฏิเสธ. ค่าทั้งหมดเป็นค่าเดาใน `offers` และ `checks` ของ `config.yaml`

```python
loan = loan_terms(app, amount)                                    # วงเงินต่ำลง ดอกเบี้ยและระยะผ่อนเดิม
loan = loan_terms(app, amount, first_amount=x, release_after=3)   # แบ่งจ่าย: ส่วนที่เหลือจ่ายเมื่อผ่อนตรงครบ 3 งวดแรก
assess({**app, "loan": loan}, verifications, sim.cfg)             # LTV, DSR ของข้อเสนอ
sim.respond_to_offer(application_id, loan)                        # "accept" หรือ "decline"
performance, hidden = sim.repay(application_id, loan)             # ผลภายใต้ข้อเสนอนั้น
```

- รายได้ เหตุไม่คาดฝัน และเจตนาของผู้กู้เหมือนเดิมทุกข้อเสนอ จึงเทียบกันได้. ยกเว้นการแบ่งจ่าย: คนตั้งใจทิ้งหนี้ครึ่งหนึ่งยอมผ่อนต่อจนได้เงินส่วนที่สอง (`wait_for_second`)
- `performance` มี `disbursed_thb` และ `second_part_released` เพิ่ม
- `income_issuer_check` ถามผู้ออกเอกสารรายได้ พบเอกสารที่ถูกแก้หรือทำขึ้น แต่ไม่พบนายจ้างที่ร่วมมือ รายได้ที่สร้างไว้ล่วงหน้า หรือรายได้ที่แจ้งเกินโดยไม่ได้แก้เอกสาร
- `process_application`, `make_outcome` และเจ้าหน้าที่พื้นฐานยังไม่ใช้ข้อเสนอ ตัวคุมการทดลองต้องเรียกเอง

วัดใน `v6_current` (seed 5 กลุ่มละ 1,500 ใบ แผนทุจริต intensity 0.6):

| กลุ่ม | รับข้อเสนอ 80% / 60% | ผิดนัดถ้าได้ 100% / 80% / 60% | ขาดทุนเฉลี่ยต่อใบ (พันบาท) 100% / 60% / แบ่งครึ่ง 3 งวด |
|---|---|---|---|
| สุจริต | 90% / 62% | 10% / 7% / 6% | 0.0 / 0.0 / 0.0 |
| ตั้งใจทิ้งหนี้ | 95% / 77% | 100% / 100% / 100% | 42.9 / 25.7 / 45.0 |
| ขบวนการยืมรถ | 87% / 59% | 88% / 88% / 88% | 79.8 / 47.4 / 67.9 |

## อะไรปลอม ปลอมแบบไหน

`describe_falsification(application, truth, verifications, cfg, documents_added=())` คืนรายการสิ่งที่เท็จของใบทุจริตแต่ละใบ ใช้ได้ทุก profile และกับข้อมูลที่รันไปแล้ว เพราะคำนวณจาก record เดิม. ผลลัพธ์เป็นเฉลย ห้ามให้เจ้าหน้าที่เห็น

- `run_batch.py` เขียน `truth/falsifications.jsonl` และ `falsification_report.md` ให้เอง; ชุดเก่าใช้ `python3 describe_run.py runs/<run_id>`
- ชื่อไทยทั้งหมดอยู่ใน `ITEMS`, `METHODS`, `DETECTION`, `GAPS` ของ `loansim/falsification.py`
- `internal_duplicate_search` ที่ "ตรวจแล้วไม่พบ" ส่วนใหญ่เพราะค้นก่อนสาขาอื่นซิงก์ข้อมูล
- เอกสารฉบับไหนถูกแก้ อนุมานจากว่าตัวเลขในเอกสารใกล้รายได้ที่แจ้งหรือรายได้จริง ถ้าสองค่านี้ใกล้กันมากจะมี `certain: false`

## intensity มีผลอย่างไร (v1)

| แผน | ผล |
|---|---|
| `income_inflation`, `collateral_overvaluation`, `condition_misrepresentation`, `debt_concealment` | มาก = ตัวเลขเท็จห่างความจริงมากขึ้น |
| `document_forgery` | มาก = เอกสารตรงกับที่แจ้งบ่อยขึ้น แต่ `tamper_score` สูงขึ้น |
| `double_pledge` | จำนวนสาขารวม 2–4 |
| `nominee_borrower` | โอกาสใช้เบอร์/ที่อยู่ร่วมกับนอมินีรายอื่น |
| `occupation_fabrication`, `ownership_fraud`, `identity_misuse` | ไม่มีผล |

## ข้อจำกัดรุ่นนี้

- อนุมัติเต็มจำนวนหรือไม่อนุมัติ ยังไม่เสนอวงเงินใหม่ และยังไม่จำลองการผ่อนหรือหนี้เสียหลังอนุมัติ
- `condition_misrepresentation` แทบไม่ทิ้งร่องรอยในใบสมัคร จับได้เมื่อสั่ง `second_appraisal`
- คนทุจริตในโลกจำลองขอวงเงินต่อมูลค่าสูงกว่าคนสุจริตเล็กน้อย (AUC ราว 0.60) เป็นพฤติกรรมที่เดาไว้ risk model จะเรียนรู้สิ่งนี้ด้วย
- ถ้าสร้างและตัดสินทีละเคส การค้นใบซ้ำในรอบ 2–3 จะเห็นใบที่คนเดิมยื่นทีหลังเฉพาะในแผนทุจริต เพราะลูกค้าเก่าสุจริตยังไม่ถูกสร้าง ผลจึงบอกใบ้เฉลย. `run_batch` ไม่มีปัญหานี้เพราะสร้างครบก่อนตัดสิน ส่วน `agents/duel/loansim_env.py` ชดเชยเองด้วย `COMES_BACK` ถ้าจะแก้ในตัวจำลองต้องเอาส่วนนั้นออกพร้อมกัน
- เอกสารเป็นข้อมูลโครงสร้าง ไม่มีภาพ
