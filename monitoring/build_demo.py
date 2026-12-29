"""สร้างหน้าเดโมแบบไม่ต้องมี server (โฟลเดอร์ demo/)
python3 build_demo.py [โฟลเดอร์ run หรือไฟล์ knowledge.db] [ข้อความต่อท้ายแถบเหลือง]   ไม่ใส่ = ใช้ข้อมูลตัวอย่าง"""
import json, os, shutil, sys
from pathlib import Path
import make_sample, reports
from reader import DbReader, RunReader, read_exams, read_points, read_rules

H = Path(__file__).resolve().parent
cfg = json.loads((H / "config.json").read_text(encoding="utf-8"))
run = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if not run and not (H / "sample_run").exists():
    make_sample.main(H / "sample_run")
is_db = bool(run) and run.is_file()
reader = DbReader(run, cfg) if is_db else RunReader(run or H / "sample_run", cfg)
rows = []
while new := reader.poll():
    rows += new
for i, r in enumerate(rows, 1):
    r["s"] = i
    for k in ("by", "case", "loss"):   # หน้าเว็บไม่ได้ใช้
        r.pop(k)
D = H / "demo"
D.mkdir(exist_ok=True)
reports.export(reports.find(os.environ.get("LOAN_SIM", H.parent), cfg.get("reports_hide", ())), D / "reports")
for f in ("stats.js", "app.js"):
    shutil.copy(H / "web" / f, D / f)
html = (H / "web/index.html").read_text(encoding="utf-8")
(D / "index.html").write_text(html.replace('data-mode="live"', 'data-mode="demo"'), encoding="utf-8")
(D / "demo_rounds.json").write_text(json.dumps({"start": max(1, len(rows) - 600), "source": run.name if run else "sample_run",
    **({"label": "เล่นซ้ำผลจำลอง", "note": "ข้อมูลสังเคราะห์จาก Agent ลูกค้ากับ Agent เจ้าหน้าที่ที่เรียนรู้สู้กัน " + " ".join(sys.argv[2:]) if is_db else "ข้อมูลสังเคราะห์จากระบบจำลอง เจ้าหน้าที่ในชุดนี้ใช้กฎตายตัว ยังไม่ใช่ Agent ที่ปรับตัวสู้กัน"} if run else {}),
     "side": {k: f(run.parent / n) for k, f, n in (("rules", read_rules, "rules.json"), ("points", read_points, "metrics.jsonl"), ("exams", read_exams, "evaluation.json"))
             if is_db and (run.parent / n).exists()} | ({"progress": reader.progress()} if is_db else {}), "thresholds": cfg["thresholds"], "rounds": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
