"""สร้างหน้าเดโมแบบไม่ต้องมี server (โฟลเดอร์ demo/)
python3 build_demo.py [โฟลเดอร์ run หรือไฟล์ knowledge.db] [ข้อความต่อท้ายแถบเหลือง]   ไม่ใส่ = ใช้ข้อมูลตัวอย่าง
รุ่นก่อน ๆ ที่มี agents/results/vN/knowledge.db จะถูกเก็บเป็น demo/run_vN.json ให้เลือกดูย้อนหลังได้"""
import json, os, shutil, sys, tempfile
from pathlib import Path
import make_sample, reports
from reader import DbReader, RunReader, history_files, read_compare, read_exams, read_history, read_points, read_rules

H = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("LOAN_SIM", H.parent))
D = H / "demo"
cfg = json.loads((H / "config.json").read_text(encoding="utf-8"))
FILES = {"rules": (read_rules, "rules.json"), "points": (read_points, "metrics.jsonl"), "exams": (read_exams, "evaluation.json"),
         "compare": (read_compare, "evaluation.json"), "scenes": (read_compare, "economy.json")}


def read_all(reader):
    rows = []
    while new := reader.poll():
        rows += new
    for i, r in enumerate(rows, 1):
        r["s"] = i
        for k in ("by", "case", "loss"):   # หน้าเว็บไม่ได้ใช้
            r.pop(k)
    return rows


def save(name, reader, rows, folder, start, source, label, history):
    side = {k: f(folder / n) for k, (f, n) in FILES.items() if (folder / n).exists()} if folder else {}
    if isinstance(reader, DbReader):
        side.update(progress=reader.progress(), rings=reader.rings())
    (D / name).write_text(json.dumps({"start": start, "source": source, **label, "side": {**side, "history": history},
        "thresholds": cfg["thresholds"], "rounds": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def run_ids(reader):
    return {r[0] for r in reader.con.execute("SELECT run_id FROM run")}


def main():
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not run and not (H / "sample_run").exists():
        make_sample.main(H / "sample_run")
    is_db = bool(run) and run.is_file()
    reader = DbReader(run, cfg) if is_db else RunReader(run or H / "sample_run", cfg)
    shutil.rmtree(D, ignore_errors=True)
    D.mkdir()
    reports.export(reports.find(ROOT, cfg.get("reports_hide", ())), D / "reports")
    for f in ("stats.js", "app.js"):
        shutil.copy(H / "web" / f, D / f)
    html = (H / "web/index.html").read_text(encoding="utf-8")
    (D / "index.html").write_text(html.replace('data-mode="live"', 'data-mode="demo"'), encoding="utf-8")
    history = read_history(ROOT, cfg.get("history_notes"), run.parent / "metrics.jsonl" if is_db else None)
    about = {r["id"]: r for r in history["runs"]}
    label = {"label": "เล่นซ้ำผลจำลอง", "note": "ข้อมูลสังเคราะห์จาก Agent ลูกค้ากับ Agent เจ้าหน้าที่ที่เรียนรู้สู้กัน " + " ".join(sys.argv[2:])} if is_db else \
        {"label": "เล่นซ้ำผลจำลอง", "note": "ข้อมูลสังเคราะห์จากระบบจำลอง เจ้าหน้าที่ในชุดนี้ใช้กฎตายตัว ยังไม่ใช่ Agent ที่ปรับตัวสู้กัน"} if run else {}
    rows = read_all(reader)
    save("demo_rounds.json", reader, rows, run.parent if is_db else None, max(1, len(rows) - 600), run.name if run else "sample_run", label, history)
    menu, mine = [{"id": "now", "file": "demo_rounds.json"}], run_ids(reader) if is_db else set()
    for name, p in sorted(history_files(ROOT).items(), key=lambda x: int(x[0][1:]) if x[0][1:].isdigit() else 0, reverse=True):
        db = p.with_name("knowledge.db")
        if not is_db or not db.exists():
            continue
        with tempfile.TemporaryDirectory() as t:   # SQLite ต้องอ่านจากดิสก์ของเครื่องนี้
            old = DbReader(shutil.copy(db, Path(t) / "k.db"), cfg)
            if run_ids(old) & mine:
                menu[0]["id"] = name
                continue
            rows, r = read_all(old), about.get(name) or {}
            note = f"ข้อมูลสังเคราะห์จาก Agent รุ่น {name[1:]}" + (f" โลกจำลอง {r['world']}" if r.get("world") else "") + (f" เพดานสงสัยคนสุจริตผิด {r['limit']}%" if r.get("limit") else "")
            save(f"run_{name}.json", old, rows, p.parent, len(rows), f"{name}/knowledge.db", {"label": "ผลย้อนหลัง", "note": note}, history)
            menu.append({"id": name, "file": f"run_{name}.json"})
    (D / "runs.json").write_text(json.dumps(menu), encoding="utf-8")


if __name__ == "__main__":
    main()
