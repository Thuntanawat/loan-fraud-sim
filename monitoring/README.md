# หน้า monitoring

ใช้ Python 3.9 ขึ้นไป ไม่ต้องติดตั้งอะไรเพิ่ม

```bash
cd loan-sim/monitoring
python3 server.py                                   # เลือกแหล่งข้อมูลเอง
python3 server.py --db /var/lib/loan-sim/run-001/knowledge.db   # Agent สองตัวที่กำลังแข่งกัน (โฟลเดอร์ --state ของ duel)
python3 server.py --runs ../simulation/runs         # อ่านไฟล์ JSONL ของ run ล่าสุด
python3 server.py --source sample                   # ข้อมูลตัวอย่าง
```

แล้วเปิด http://127.0.0.1:8080 หน้าอัปเดตทุก 2 วินาที หยุดด้วย Ctrl+C

- ลำดับการเลือกอัตโนมัติ: `--db` → ไฟล์ใน `runs/` → ข้อมูลตัวอย่าง (มีแถบเหลืองบอกเสมอ)
- Agent บันทึกเป็นชุดละ 1,000 ใบสมัคร ที่ความเร็วเริ่มต้นหน้าจอจึงขยับราวทุก 8 นาที ลด `checkpoint_every` ของ duel ได้ถ้าอยากให้ถี่ขึ้น
- ส่วน “เจ้าหน้าที่ป้องกันได้ดีขึ้นแค่ไหน” ใช้ตาราง `kn_rollup` ในฐานข้อมูล (อัตราหลุดต่อวิธี นับทุกเคสของ run ล่าสุด) และ `metrics.jsonl` (กราฟเส้น) ถ้าไม่มีทั้งสองอย่าง ส่วนนี้จะไม่แสดง
- กราฟผลสอบใช้ `exam_fraud_blocked_rate` ใน `metrics.jsonl` และเส้นเทียบรุ่นจาก `evaluation.json` ในโฟลเดอร์เดียวกัน (ไม่มีก็ได้)
- รายการกฎและคะแนน reward อ่านจาก `rules.json` และ `metrics.jsonl` ในโฟลเดอร์เดียวกับ `--db` ถ้าอยู่ที่อื่นให้ระบุ `--state`
- หน้านี้อ่านอย่างเดียว ไม่หยุดหรือสั่ง Agent
- หน้านี้มีเฉลยและไม่มีระบบล็อกอิน จึงเปิดเฉพาะในเครื่อง หากอยู่บน server ให้เข้าผ่าน SSH tunnel: `ssh -L 8080:127.0.0.1:8080 user@server`
- กราฟใช้ข้อมูลล่าสุดไม่เกิน 20,000 รอบ (`keep_rounds`) ส่วนยอดรวมนับทุกรอบ
- เกณฑ์แบ่งปัจจัยใน `config.json` เป็นค่าสมมติ
- วิธีคิดสถิติอยู่ท้ายหน้าเว็บ และใน `web/stats.js`

ทดสอบ: `python3 -m unittest discover tests` และ `node tests/test_stats.js`
