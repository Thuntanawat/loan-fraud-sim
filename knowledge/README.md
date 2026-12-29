# ฐานข้อมูล knowledge

ใช้ Python 3.11 ขึ้นไป ไม่ต้องติดตั้งอะไรเพิ่ม รันคำสั่งจากโฟลเดอร์นี้

```bash
python -m loankb sample  /tmp/k.db -n 2000                 # รอบตัวอย่าง
python -m loankb import  /tmp/k.db ../simulation/runs/<run_id>
python -m loankb stats   /tmp/k.db
python -m loankb query   /tmp/k.db "SELECT * FROM v_round WHERE result = 'fraud_approved' LIMIT 5"
python -m loankb export  /tmp/k.db risk.csv                # เฉพาะผลจริงจากระบบจำลอง, ข้อมูลตัวอย่างใช้ --data sample
python -m loankb snapshot /tmp/k.db /path/to/knowledge.db
python -m pytest -q
```

- [`SCHEMA.md`](SCHEMA.md): ตาราง view และวิธีเขียนจาก agent
- [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md): ความหมายทุกคอลัมน์

ฐานข้อมูลและ CSV ตัวอย่างไม่ได้เก็บใน repository เพราะไฟล์ใหญ่ สร้างใหม่ได้ด้วยคำสั่งข้างบน และสร้าง run ได้ที่ `../simulation/`
