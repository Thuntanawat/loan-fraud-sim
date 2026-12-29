# loan-fraud-sim

ระบบจำลองบริษัทสินเชื่อแบบมีหลักประกัน ที่ Agent สองตัวแข่งและเรียนรู้จากกัน: ลูกค้าที่พยายามทุจริต กับเจ้าหน้าที่ที่ต้องกันไม่ให้ทุจริตผ่านอนุมัติ ใช้ศึกษาการป้องกันทุจริตและทำ risk score

ข้อมูลทั้งหมดเป็นข้อมูลสังเคราะห์ ไม่มีลูกค้าหรือเอกสารจริง ตัวเลขบอกผลในโลกจำลองเท่านั้น ไม่ใช่อัตราทุจริตจริง

**[เปิดหน้า monitoring](https://thuntanawat.github.io/loan-fraud-sim/)** (เล่นซ้ำผลที่รันเสร็จแล้ว ไม่ใช่ผลสด)

| โฟลเดอร์ | เนื้อหา |
|---|---|
| [`simulation/`](simulation/README.md) | โลกจำลอง เกณฑ์สินเชื่อ และเศรษฐกิจ |
| [`agents/`](agents/README.md) | Agent ทั้งสองฝ่าย วิธีรันบน server และผลแต่ละรุ่น |
| [`knowledge/`](knowledge/README.md) | ฐานข้อมูลเก็บผลทุกเคส และการส่งออกไปทำ risk score |
| [`analysis/`](analysis/README.md) | วิเคราะห์ทุจริตที่ผ่าน ทุจริตที่ถูกกัน และสุจริตที่ถูกสงสัย |
| [`monitoring/`](monitoring/README.md) | หน้าเฝ้าดู และ network graph ของปัจจัย |
| [`history/`](history/README.md) | ผลและฐานข้อมูลของทุกรอบ และวิธีเก็บรอบใหม่ต่อท้าย |

รูปแบบข้อมูลที่ใช้ร่วมกันอยู่ใน [`DATA_FORMAT.md`](DATA_FORMAT.md)

## เริ่มใช้

ใช้ Linux และ Python 3.11 ขึ้นไป

```bash
pip install -r requirements.txt
cd agents
python3 -m duel start --state /var/tmp/run-001 --config deploy/loan-duel.json   # เริ่มแข่ง

# อีกหน้าต่าง
cd monitoring
python3 server.py --db /var/tmp/run-001/knowledge.db                            # เปิด http://127.0.0.1:8080
```

GitHub Pages แสดงได้เฉพาะหน้าเว็บ การรัน Agent ตลอด 24 ชั่วโมงต้องใช้ server ดูวิธีใน [`agents/README.md`](agents/README.md)

สถิติของทุกรอบที่เคยรันอยู่ใน [`history/`](history/README.md) ฐานข้อมูลเก็บแบบบีบอัด
