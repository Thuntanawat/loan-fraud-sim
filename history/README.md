# ผลการรันทุกรอบ

เก็บผลเก่าไว้ทั้งหมด ผลรอบใหม่เพิ่มเป็นโฟลเดอร์ใหม่ต่อท้าย ไม่เขียนทับของเดิม

| ลำดับ | รอบ (เวลาไทย) | ใบสมัคร | สถิติและรายงาน | ฐานข้อมูล |
|---|---|---|---|---|
| 1 | Agent รุ่น 1 (29 ธ.ค. 2569 02:11) | 99,014 | [`agents/results/`](../agents/results/) | ไม่ได้เก็บไว้ตอนรัน |
| 2 | Agent รุ่น 2 (29 ธ.ค. 2569 02:42) | 49,025 | [`agents/results/v2/`](../agents/results/v2/) | `agents-v2/` |
| 3 | Agent รุ่น 3 (29 ธ.ค. 2569 03:17) | 49,029 | [`agents/results/v3/`](../agents/results/v3/) | `agents-v3/` |
| 4 | Agent รุ่น 4 (29 ธ.ค. 2569 10:23) | 49,033 | [`agents/results/v4/`](../agents/results/v4/) | `agents-v4/` |
| 5 | Agent รุ่น 5 เรียนต่อจากรุ่น 4 (29 ธ.ค. 2569 11:38) | 99,042 | [`agents/results/v5/`](../agents/results/v5/) | `agents-v5/` |
| 6 | Agent รุ่น 6 เรียนต่อจากรุ่น 5 (30 ธ.ค. 2569 11:32) | 99,042 | [`agents/results/v6/`](../agents/results/v6/) | `agents-v6/` |
| 7 | Agent รุ่น 7 เรียนต่อจากรุ่น 6 (31 ธ.ค. 2569 00:46) | 99,047 | [`agents/results/v7/`](../agents/results/v7/) | `agents-v7/` |

จำนวนใบสมัครนับจาก `metrics.jsonl` ซึ่งนับทุกเคส ส่วนฐานข้อมูลสุ่มเก็บรายละเอียดไว้ราว 11,000 ใบต่อรอบ (ตั้งแต่รุ่น 5 เก็บมากกว่า 23,000 ใบ) ผลวิเคราะห์ทุกรุ่นอยู่ใน [`analysis/results/`](../analysis/results/)

ผลจำลองที่เจ้าหน้าที่ใช้กฎคงที่ ยังไม่มี Agent แข่งกัน:

- `sim-seed7-n1000-r2/`, `sim-v2-seed7-n2000/`, `sim-v3-seed7/` (3 ภาวะเศรษฐกิจ)
- `sim-v4_current-seed7-n2000/`: โลก v4 ที่ทุกแผนปลอมเอกสารระบุได้ว่าเอกสารฉบับไหนถูกปลอม
- `sim-v5_current-seed7-n2000-r2/`: โลก v5 ที่มีขบวนการยืมรถไปหลอกจำนำ
- `sim-v6_current-seed7-n2000/`: โลก v6 ที่มีการยืนยันเอกสารรายได้กับผู้ออก
- `sim-v5_current-seed7-n2000/`: เลิกใช้ เพราะวิธีสุ่มแผนทำให้เอกสารไม่ตรงทุกใบในบางกลุ่ม เก็บไว้เป็นประวัติ
- `sim-seed7-n1000/`: เลิกใช้ เพราะจำนวนงวดบอกใบ้ว่าใบไหนทุจริต เก็บไว้เป็นประวัติ
- `simulation-runs.tar.xz`: ไฟล์ดิบของชุดจำลองถึงโลก v3 ส่วนโลก v4 เป็นต้นไปอยู่ในโฟลเดอร์ของตัวเอง

## เปิดฐานข้อมูลเก่า

```bash
xz -dk history/agents-v4/knowledge.db.xz
python3 monitoring/server.py --db history/agents-v4/knowledge.db
```

## เรียนรู้ต่อจากรอบล่าสุด

```bash
python3 history/add_run.py --restore agents-v7 /var/tmp/v7
```

แล้วตั้ง `"learn_from": "/var/tmp/v7/learned.json"` ใน config ของรอบใหม่ (เช่นใน `agents/deploy/loan-duel.json`) ทั้งสองฝ่ายจะเริ่มจากความรู้เดิม และ `cases_with_earlier_runs` นับต่อเนื่อง วิธีนี้ใช้ข้ามรุ่นของโค้ดได้ ถ้าไม่ตั้ง Agent จะเริ่มเรียนใหม่จากศูนย์

ถ้าต้องการรันต่อในรอบเดิม ให้สั่ง `duel start --state /var/tmp/v7` ได้เลย แต่ต้องใช้โค้ดของรุ่นนั้น รุ่น 3–6 ก็มี checkpoint ส่วนรุ่น 1 และ 2 ไม่มีเหลืออยู่ จึงดูผลย้อนหลังได้อย่างเดียว

## เก็บผลรอบใหม่

```bash
python3 history/add_run.py /var/lib/loan-sim/run-001 agents-v8      # หลังสั่ง duel stop
```

`checkpoint.json` และ `knowledge.db` มีเฉลยของระบบจำลองอยู่ข้างใน ห้ามให้ Agent เจ้าหน้าที่อ่าน
