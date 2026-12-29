import argparse
import json
import sys

from .db import KnowledgeDB
from .describe import describe_db
from .export import export_csv, export_falsifications
from .sample import sample_cases


def table(rows):
    if not rows:
        return "(ไม่มีข้อมูล)"
    lines = [list(rows[0])] + [["" if v is None else str(v) for v in r.values()] for r in rows]
    width = [max(len(line[i]) for line in lines) for i in range(len(lines[0]))]
    return "\n".join("  ".join(c.ljust(w) for c, w in zip(line, width)).rstrip() for line in lines)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m loankb", description="ฐานข้อมูล knowledge ของ loan-sim")
    sub = p.add_subparsers(dest="cmd", required=True)

    def command(name, text):
        c = sub.add_parser(name, help=text)
        c.add_argument("db")
        return c

    command("init", "สร้างฐานข้อมูลเปล่า")
    c = command("import", "นำเข้า runs/<run_id> (ทำซ้ำได้)")
    c.add_argument("run_dir", nargs="+")
    c.add_argument("--sample", action="store_true", help="ทำเครื่องหมายว่าเป็นข้อมูลตัวอย่าง")
    c = command("sample", "สร้างรอบตัวอย่าง")
    c.add_argument("-n", type=int, default=300)
    c.add_argument("--seed", type=int, default=7)
    command("stats", "สรุปผลและรูปแบบที่พบ")
    c = command("query", "รัน SQL แบบอ่านอย่างเดียว")
    c.add_argument("sql")
    c.add_argument("--json", action="store_true")
    c = command("export", "ส่งออกตารางแบนเป็น CSV")
    c.add_argument("csv")
    c.add_argument("--data", choices=["real", "sample", "all"], default="real")
    c.add_argument("--stage", choices=["decision", "application"], default="decision")
    c = command("falsifications", "ส่งออกรายการที่ปลอมหรือเท็จเป็น CSV (1 แถวต่อ 1 รายการ)")
    c.add_argument("csv")
    c.add_argument("--data", choices=["real", "sample", "all"], default="real")
    c.add_argument("--passed", action="store_true", help="เฉพาะใบที่ทุจริตแล้วผ่านอนุมัติ")
    command("describe", "เติมรายละเอียดการปลอมให้รอบเก่าที่ยังไม่มี")
    c = command("snapshot", "สำเนาฐานข้อมูลขณะที่ยังเขียนอยู่")
    c.add_argument("target")
    a = p.parse_args(argv)

    if a.cmd in ("init", "import", "sample", "describe"):
        with KnowledgeDB(a.db) as db:
            if a.cmd == "import":
                for d in a.run_dir:
                    print(json.dumps(db.import_run(d, a.sample), ensure_ascii=False))
            elif a.cmd == "describe":
                print(json.dumps(describe_db(db), ensure_ascii=False))
            elif a.cmd == "sample":
                run_id = f"sample-seed{a.seed}-n{a.n}"
                db.start_run(run_id, is_sample=True, config={"generator": "loankb.sample", "seed": a.seed})
                print(f"{run_id}: {db.record_batch(run_id, 'all', sample_cases(a.n, a.seed))} รอบ")
        return 0
    with KnowledgeDB.open_reader(a.db) as db:
        if a.cmd == "stats":
            for title, sql in (
                ("ผลของรอบ", "SELECT is_sample, result, COUNT(*) AS n FROM v_round GROUP BY 1, 2"),
                ("ทุจริตแต่ละแบบผ่านอนุมัติบ่อยแค่ไหน (n >= 20)",
                 "SELECT * FROM kn_fraud_type_rate WHERE n >= 20 ORDER BY approve_rate DESC LIMIT 15"),
                ("เอกสารและข้อมูลเท็จที่ผ่านอนุมัติมากที่สุด",
                 "SELECT item, method, SUM(n) AS n, SUM(n_approved) AS n_approved, "
                 "SUM(passed_not_checked) AS not_checked, SUM(passed_checked_but_missed) AS missed, "
                 "SUM(passed_no_direct_check) AS no_check, SUM(passed_although_found) AS found "
                 "FROM kn_falsification GROUP BY 1, 2 ORDER BY 4 DESC LIMIT 15"),
                ("รูปแบบที่พบบ่อย",
                 "SELECT kind, is_sample, collateral_type, fraud_types, decisive_codes, n "
                 "FROM kn_pattern ORDER BY n DESC LIMIT 15"),
            ):
                print(f"\n{title}\n{table(db.query(sql))}")
        elif a.cmd == "query":
            rows = db.query(a.sql)
            print(json.dumps(rows, ensure_ascii=False, indent=1) if a.json else table(rows))
        elif a.cmd == "falsifications":
            print(f"{a.csv}: {export_falsifications(db, a.csv, a.data, a.passed)} แถว")
        elif a.cmd == "snapshot":
            db.snapshot(a.target)
            print(a.target)
        else:
            n = export_csv(db, a.csv, a.data, a.stage)
            if not n:
                print(f"ไม่มีรอบที่จบแล้วสำหรับ --data {a.data}", file=sys.stderr)
                return 1
            print(f"{a.csv}: {n} แถว")
    return 0


if __name__ == "__main__":
    sys.exit(main())
