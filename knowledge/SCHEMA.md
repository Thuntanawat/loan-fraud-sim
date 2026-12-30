# ฐานข้อมูล knowledge: schema `0.7`

SQLite ไฟล์เดียว นิยามเต็มอยู่ที่ [`loankb/schema.sql`](loankb/schema.sql) ข้อมูลเข้าตรงกับ `../DATA_FORMAT.md` เวอร์ชัน 0.1 ความหมายทุกคอลัมน์อยู่ใน `DATA_DICTIONARY.md`

## ชื่อขึ้นต้นบอกว่าใครอ่านได้

| ขึ้นต้น | เนื้อหา | Agent เจ้าหน้าที่ | Monitoring / วิเคราะห์ |
|---|---|---|---|
| `obs_` | สิ่งที่รู้ตอนตัดสินใจ | อ่านได้ | อ่านได้ |
| `truth_` | เฉลยซ่อน | **ห้าม** | อ่านได้ |
| `post_` | ประวัติผ่อน รู้หลังอนุมัติหลายเดือน | **ห้าม** (ดู `repayments_known`) | อ่านได้ |
| `kn_`, `v_round` | สรุปหลังจบรอบ ใช้เฉลย | **ห้าม** | อ่านได้ |
| `run`, `v_signal` | ข้อมูลรอบรัน และสัญญาณที่พบ | อ่านได้ | อ่านได้ |

ทุกตารางเชื่อมด้วย `(run_id, application_id)` คู่กัน เพราะรัน seed เดิมซ้ำอาจได้ `application_id` เดิม

## ตาราง

| ตาราง | 1 แถวคือ |
|---|---|
| `run` | การรัน 1 ครั้ง (`is_sample=1` คือข้อมูลตัวอย่าง) |
| `obs_application` | ใบสมัคร พร้อมผู้กู้ หลักประกัน และเงื่อนไขกู้ |
| `obs_document` | เอกสาร 1 ฉบับ |
| `obs_verification` | ผลตรวจ 1 รายการ |
| `obs_decision` | คำตัดสิน 1 รอบ มี LTV, DSR, IRR |
| `obs_decision_reason` | เหตุผล 1 ข้อของคำตัดสิน |
| `truth_run_config` | seed และ config ของการรัน |
| `truth_label` | เฉลยของใบสมัคร กลยุทธ์ และเวอร์ชัน agent ลูกค้า |
| `truth_manipulation` | วิธีทุจริต 1 แบบในใบสมัคร |
| `truth_falsification` | เอกสารหรือข้อมูลเท็จ 1 รายการ ปลอมแบบไหน และทำไมจึงผ่าน |
| `truth_outcome` | ผลแพ้ชนะของรอบที่จบแล้ว |
| `post_repayment` | ประวัติผ่อนของใบที่อนุมัติ |
| `kn_lesson` | บทเรียนเป็นข้อความที่เขียนหลังจบรอบ |
| `kn_rollup` | จำนวนรอบทั้งหมดต่อวันและผลลัพธ์ รวมรอบที่ไม่ได้เก็บรายละเอียด |
| `kn_batch` | ชุดที่บันทึกแล้ว ใช้กันการบันทึกซ้ำ |

เวอร์ชัน agent ลูกค้าอยู่ฝั่งเฉลย เพราะบอกใบ้ได้ว่าใบสมัครไหนทุจริต

## View

- `v_round`: 1 แถวต่อรอบที่จบแล้ว ใช้กับ monitoring ได้ทันที
- `v_signal`: 1 แถวต่อสัญญาณที่พบ ไม่มีเฉลย
- `kn_pattern`: รูปแบบที่ป้องกันสำเร็จ (`defence`) และที่ทุจริตผ่าน (`attack`) พร้อมจำนวน `n`
- `v_falsification`: 1 แถวต่อรายการเท็จ พร้อมผลของใบสมัคร
- `kn_falsification`: สรุปว่าอะไรปลอม ปลอมแบบไหน ผ่านกี่ใบ และผ่านเพราะอะไร
- `kn_ring`: ขบวนการจัดหารถทีละขบวนการ ส่งกี่ใบ ผ่านกี่ใบ รถหายกี่คัน
- `kn_credit_result`: หนี้เสีย ขาดทุน และกำไรของใบที่อนุมัติ แยกตามภาวะเศรษฐกิจและหลักประกัน
- `kn_fraud_type_rate`: อัตราที่ทุจริตแต่ละแบบผ่านอนุมัติ แยกตามหลักประกัน

## สำหรับหน้า monitoring

ดึงเฉพาะรอบใหม่ด้วย `seq` ซึ่งเพิ่มขึ้นตามลำดับที่รอบจบ:

```sql
SELECT * FROM v_round WHERE seq > :last_seq ORDER BY seq LIMIT 500;
```

`signals`, `checks_run`, `fraud_types`, `decisive_codes` เป็น JSON array

`sample_weight` บอกว่าแถวนี้แทนกี่รอบจริง ถ้าเปิดการสุ่มเก็บ ให้คิดอัตราด้วย `SUM(sample_weight)` หรือใช้ `kn_rollup` แทน `COUNT(*)`

## สำหรับ agent

```python
from loankb import KnowledgeDB
from loankb.db import DEFAULT_KEEP

db = KnowledgeDB("/var/lib/loan-sim/knowledge.db")
db.start_run("run-001", is_sample=False)
db.record_batch("run-001", batch_id="000042", cases=[
    {"application": {...}, "verifications": [...], "decisions": [...], "truth": {...}, "outcome": {...}, "documents_added": [...], "repayment": {...},
     "falsifications": {"application_id": ..., "items": [...]}},  # ตาม DATA_FORMAT.md
], keep=DEFAULT_KEEP)
officer = KnowledgeDB.open_officer("/var/lib/loan-sim/knowledge.db")
```

- `record_batch` บันทึกทั้งชุดใน transaction เดียว ส่ง `batch_id` เดิมซ้ำหลังเครื่องล้มจะถูกข้าม จึงต้องแบ่งชุดแบบเดิมเมื่อส่งซ้ำ
- `documents_added`, `repayment` และ `falsifications` ไม่ใส่ก็ได้ รอบที่ยังไม่มีรายละเอียดการปลอมเติมภายหลังได้ด้วย `python -m loankb describe <db>`
- เจ้าหน้าที่ที่เรียนรู้จากหนี้เสีย ให้ตัวรันดึง `db.repayments_known(run_id, as_of)` ซึ่งคืนเฉพาะผลที่รู้แล้ว ณ เวลานั้น แล้วส่งต่อให้ agent
- `outcome` ไม่ใส่ก็ได้ ระบบจะเทียบคำตัดสินกับเฉลยให้ ถ้าใส่มาแล้วขัดกันจะแจ้งข้อผิดพลาด
- `application_id` เดิมที่เนื้อหาต่างไปจะเกิด `ConflictError` ส่วนข้อมูลเฉลยที่หลุดไปอยู่ในใบสมัคร ผลตรวจ หรือคำตัดสินจะเกิด `LeakageError`
- `open_officer` อ่านตารางเฉลยไม่ได้ แต่เห็นใบสมัครของทุกสาขาทันที ถ้าต้องการช่วงหน่วงระหว่างสาขา ให้ใช้ผล `internal_duplicate_search`

field เพิ่มเติมที่รับได้ (ไม่บังคับ)

| ใส่ใน | field |
|---|---|
| `truth` | `agent_version`, `episode_no`, `attempt_no` และ `source` คือชื่อ agent ลูกค้า |
| `decision` (ชั้นนอกสุด) | `fraud_score`, `score_threshold`, `top_features` และ `decided_by` คือชื่อพร้อมเวอร์ชัน agent เจ้าหน้าที่ เมื่ออนุมัติต่างจากที่ขอ ใส่ `approved_terms` (รูปแบบเดียวกับ `loan`) และวงเงินใหม่ใน `approved_amount` |
| `outcome` | `offer_accepted`: false เมื่อลูกค้าไม่รับข้อเสนอ |

### ขนาดข้อมูลและการสุ่มเก็บ

1 รอบใช้ประมาณ 4 KB ถ้าเก็บทุกรอบที่ 10 รอบต่อวินาทีจะโตประมาณ 3.4 GB ต่อวัน `DEFAULT_KEEP` เก็บทุจริตที่ผ่านอนุมัติและใบที่เป็นหนี้เสียทั้งหมด เก็บทุจริตที่ถูกจับได้และคนสุจริตที่ถูกปฏิเสธ 20% และคนสุจริตที่อนุมัติ 5% (**ตัวเลขนี้เป็นการเดา ปรับได้**) ทุกรอบยังถูกนับใน `kn_rollup`

ถ้าเขียนเป็น JSONL อยู่แล้ว ใช้ `python -m loankb import <db> runs/<run_id>` ทำซ้ำได้โดยไม่เกิดแถวซ้ำ รอบจะนับว่าจบเมื่ออยู่ใน `truth/outcomes.jsonl` แล้ว วิธีนี้เก็บทุกรอบและไม่นับใน `kn_rollup`

## ที่เก็บไฟล์

ฐานข้อมูลที่กำลังเขียนต้องอยู่บนดิสก์ของ server เอง ไม่ใช่โฟลเดอร์ไฟล์กลาง เพราะ SQLite ล็อกไฟล์บนดิสก์เครือข่ายได้ไม่แน่นอน ส่งสำเนาไปไฟล์กลางด้วย `python -m loankb snapshot`

## ประวัติ

- 0.7 (30 ธ.ค. 2569): รับ profile v6 ได้แก่ การยืนยันเอกสารรายได้กับผู้ออก การแบ่งจ่าย และข้อเสนอวงเงินที่ต่างจากที่ขอ
- 0.6 (30 ธ.ค. 2569): รับ profile v5 ได้แก่ ขบวนการจัดหารถ ผู้แนะนำ การถือครอง และการยืนยันกับเจ้าของเดิม
- 0.5 (29 ธ.ค. 2569): เก็บรายละเอียดว่าเอกสารหรือข้อมูลใดเท็จ เท็จแบบไหน และทำไมจึงผ่าน
- 0.4 (29 ธ.ค. 2569): รับ profile v3 ได้แก่ เศรษฐกิจ รายจ่ายครัวเรือน การผ่อน หนี้เสีย และ `strategic_default`
- 0.3 (29 ธ.ค. 2569): รับกลโกง v2 อีก 4 แบบ และเก็บ `tactics` เป็นคอลัมน์ฝั่งเฉลย ไฟล์รุ่นเก่าอัปเกรดเองเมื่อเปิดด้วย `KnowledgeDB(path)`
- 0.2 (28 ธ.ค. 2569): รับ `documents_added`, `requested_documents`, `matched_on`, `eligible_on_truth` เปิดไฟล์ 0.1 ด้วย `KnowledgeDB(path)` แล้วจะเพิ่มคอลัมน์ให้เองโดยข้อมูลเดิมอยู่ครบ
- 0.1: ฉบับแรก
