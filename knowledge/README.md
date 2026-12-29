# ฐานข้อมูล knowledge

ใช้ Python 3.11 ขึ้นไป ไม่ต้องติดตั้งอะไรเพิ่ม รันคำสั่งจากโฟลเดอร์นี้

```bash
python -m loankb sample  /tmp/k.db -n 2000                 # รอบตัวอย่าง
python -m loankb import  /tmp/k.db ../simulation/runs/<run_id>
python -m loankb stats   /tmp/k.db
python -m loankb query   /tmp/k.db "SELECT * FROM v_round WHERE result = 'fraud_approved' LIMIT 5"
python -m loankb export  /tmp/k.db risk.csv                # เฉพาะผลจริงจากระบบจำลอง, ข้อมูลตัวอย่างใช้ --data sample
python -m loankb falsifications /tmp/k.db passed.csv --passed  # อะไรปลอม ปลอมแบบไหน ในใบที่ผ่านอนุมัติ
python -m loankb describe /tmp/k.db                  # เติมรายละเอียดการปลอมให้ฐานข้อมูลรุ่นเก่า
python -m loankb snapshot /tmp/k.db /path/to/knowledge.db
python -m pytest -q
```

- [`SCHEMA.md`](SCHEMA.md): ตาราง view และวิธีเขียนจาก agent
- [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md): ความหมายทุกคอลัมน์
- `*/falsifications.csv`: รายการว่าอะไรปลอมและปลอมแบบไหน ในชุดจำลองที่เจ้าหน้าที่ใช้กฎพื้นฐาน

ฐานข้อมูลของทุกรอบอยู่ใน [`../history/`](../history/README.md) รวมถึง `agents-v5/falsifications_passed.csv.xz` คือรายการปลอมของใบทุจริตที่ผ่านอนุมัติในการแข่งของ Agent รุ่น 5
