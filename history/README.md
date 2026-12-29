# ผลการรันทุกรอบ

เก็บผลเก่าไว้ทั้งหมด ผลรอบใหม่เพิ่มเป็นโฟลเดอร์ใหม่ต่อท้าย ไม่เขียนทับของเดิม

| ลำดับ | รอบ (เวลาไทย) | ใบสมัคร | สถิติและรายงาน | ฐานข้อมูล |
|---|---|---|---|---|
| 1 | Agent รุ่น 1 (29 ธ.ค. 2569 02:11) | 99,014 | [`agents/results/`](../agents/results/) | ไม่ได้เก็บไว้ตอนรัน |
| 2 | Agent รุ่น 2 (29 ธ.ค. 2569 02:42) | 49,025 | [`agents/results/v2/`](../agents/results/v2/) | `agents-v2/` |
| 3 | Agent รุ่น 3 (29 ธ.ค. 2569 03:17) | 49,029 | [`agents/results/v3/`](../agents/results/v3/) | `agents-v3/` |
| 4 | Agent รุ่น 4 (29 ธ.ค. 2569 10:23) | 49,033 | [`agents/results/v4/`](../agents/results/v4/) | `agents-v4/` |

จำนวนใบสมัครนับจาก `metrics.jsonl` ซึ่งนับทุกเคส ส่วนฐานข้อมูลสุ่มเก็บรายละเอียดไว้ราว 11,000 ใบต่อรอบ ผลวิเคราะห์ทุกรุ่นอยู่ใน [`analysis/results/`](../analysis/results/)

ผลจำลองที่เจ้าหน้าที่ใช้กฎคงที่ ยังไม่มี Agent แข่งกัน:

- `sim-seed7-n1000-r2/`, `sim-v2-seed7-n2000/`, `sim-v3-seed7/` (3 ภาวะเศรษฐกิจ)
- `sim-seed7-n1000/`: เลิกใช้ เพราะจำนวนงวดบอกใบ้ว่าใบไหนทุจริต เก็บไว้เป็นประวัติ
- `simulation-runs.tar.xz`: ไฟล์ดิบของทุกชุดจำลอง

## เปิดฐานข้อมูลเก่า

```bash
xz -dk history/agents-v4/knowledge.db.xz
python3 monitoring/server.py --db history/agents-v4/knowledge.db
```

## เก็บผลรอบใหม่ และรันต่อจากเดิม

```bash
python3 history/add_run.py /var/lib/loan-sim/run-001 agents-v5      # หลังสั่ง duel stop
python3 history/add_run.py --restore agents-v5 /var/lib/loan-sim/run-002
```

โฟลเดอร์ที่กู้คืนมี `checkpoint.json` จึงสั่ง `duel start` แล้ว Agent เรียนรู้ต่อจากจุดเดิมได้ ถ้าใช้โค้ดและ config เดิม

รุ่น 3 และ 4 มี checkpoint เก็บไว้ รุ่น 4 ทดสอบแล้วว่ากู้คืนและรันต่อด้วยโค้ดปัจจุบันได้ ส่วนรุ่น 3 ต้องใช้โค้ดของรุ่นนั้น รุ่น 1 และ 2 ไม่มี checkpoint เหลืออยู่ จึงดูผลย้อนหลังได้อย่างเดียว

`checkpoint.json` มีเฉลยของระบบจำลองอยู่ข้างใน ห้ามให้ Agent เจ้าหน้าที่อ่าน
