"""สร้าง report.html ไฟล์เดียวจบ จากรายงานที่ส่งออกเป็น Markdown

    python3 build_report.py รายงาน.md --updated "29 ธ.ค. 2569" --out report.html

บรรทัดวันที่กับชื่อผู้เขียนถูกตัดออก เพราะหน้านี้เปิดเป็นสาธารณะ กราฟวาดใหม่จาก results/v2-limit10
"""
import argparse
import csv
import html
import re
from pathlib import Path

NAMES = {"document_forgery": "แก้ไขเอกสาร", "staged_income": "สร้างประวัติรายได้ล่วงหน้า", "condition_misrepresentation": "ปิดบังสภาพทรัพย์",
         "nominee_borrower": "กู้แทนผู้อื่น", "appraiser_collusion": "ผู้ประเมินร่วมมือ", "loan_stacking": "กู้ซ้อนหลายสาขา",
         "income_inflation": "แจ้งรายได้เกินจริง", "identity_misuse": "ใช้ตัวตนผู้อื่น", "employer_collusion": "นายจ้างร่วมมือ",
         "double_pledge": "หลักประกันเดียวยื่นหลายสาขา", "collateral_overvaluation": "ประเมินราคาสูงเกิน", "debt_concealment": "ปิดบังหนี้เดิม",
         "occupation_fabrication": "แจ้งอาชีพเท็จ", "ownership_fraud": "ไม่ใช่เจ้าของหรือติดภาระ"}
SIGNALS = {"ลงพื้นที่: ผู้กู้ไม่ใช่ผู้ใช้จริง": "ลงพื้นที่แล้วว่าไม่ใช่ผู้ใช้จริง", "ค้นใบซ้ำ: person": "ค้นพบใบสมัครอื่นของคนเดิม",
           "ไม่ผ่าน income_crosscheck": "ตรวจรายได้ไม่ผ่าน", "ยืนยันนายจ้างไม่ได้": "ยืนยันนายจ้างไม่ได้",
           "ไม่ผ่าน second_appraisal": "ประเมินซ้ำได้ราคาต่ำ", "เอกสาร: สัญญาณแก้ไข": "เอกสารมีสัญญาณแก้ไข"}
CSS = """:root{color-scheme:light dark;--bg:#fff;--fg:#1c1c1a;--dim:#5f5e58;--line:#dddbd3;--head:#f5f4ef;--bar:#2f6fb5;--mute:#a9a79e}
@media(prefers-color-scheme:dark){:root{--bg:#1b1b19;--fg:#ecebe5;--dim:#aaa89f;--line:#3d3c38;--head:#272623;--bar:#6aa5e4;--mute:#77756d}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.7 "Noto Sans Thai","Sarabun","Leelawadee UI",Thonburi,system-ui,sans-serif}
main{max-width:820px;margin:0 auto;padding:32px 20px 64px}h1{font-size:28px;line-height:1.35;margin:0}h2{font-size:21px;line-height:1.4;margin:40px 0 8px}
p,li{max-width:72ch}.dim,figcaption{color:var(--dim);font-size:14px}.wide{overflow-x:auto;margin:16px 0}table{border-collapse:collapse;width:100%;font-size:15px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--line);vertical-align:top}th{background:var(--head);font-weight:600}td:first-child{min-width:11em}
figure{margin:20px 0}figure b{display:block}.row{display:grid;grid-template-columns:minmax(9em,34%) 1fr;gap:12px;align-items:center;font-size:14px;margin:5px 0}
.row span:first-child{text-align:right;line-height:1.35}.track{display:flex;align-items:center;gap:8px;padding-right:3.6em}.track i{height:16px;background:var(--mute);flex:none}.track i.on{background:var(--bar)}.track em{font-style:normal;margin-right:-3.6em}"""


def inline(s):
    s = html.escape(re.sub(r"\\([\\`*_{}\[\]()#+\-.!|~<>])", r"\1", s), quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


def chart(title, unit, rows, note):
    top = max(r[1] for r in rows)
    bars = "".join(f'<div class="row"><span>{html.escape(n)}</span><span class="track"><i class="{"on" if on else ""}" style="width:{v / top * 100:.1f}%"></i><em>{v:.1f}%</em></span></div>' for n, v, on in rows)
    return f'<figure><b>{title}</b><span class="dim">{unit}</span>{bars}<figcaption>{note}</figcaption></figure>'


def charts(res):
    read = lambda f: list(csv.DictReader(open(res / f, encoding="utf-8")))
    types = [(NAMES[r["type"]], float(r["rate"]) * 100, i < 2) for i, r in enumerate(read("fraud_types.csv"))]
    sig = {r["signal"]: float(r["honest_wrongly_refused"]) * 100 for r in read("signals.csv")}
    clean = next(float(r["rate"]) * 100 for r in read("returning.csv") if "ไม่มีผลตรวจเตือน" in r["group"])
    warn = sorted(((n, sig[k], True) for k, n in SIGNALS.items()), key=lambda r: -r[1]) + [("ลูกค้าใหม่ ไม่มีผลตรวจใดเตือน", clean, False)]
    return [chart("แก้ไขเอกสารและสร้างประวัติรายได้ผ่านบ่อยที่สุด ราว 15–16%", "ร้อยละของใบทุจริตที่ใช้วิธีนั้นแล้วได้รับอนุมัติ (ใบหนึ่งใช้ได้หลายวิธี)", types, "ผลของรุ่น 2"),
            chart("คนสุจริตที่เจอผลตรวจเตือน ถูกปฏิเสธได้ถึง 98.5%", "ร้อยละของคนสุจริตที่ผ่านเกณฑ์สินเชื่อ แต่ถูกปฏิเสธเพราะสงสัยว่าทุจริต แยกตามสิ่งที่พบ", warn, "ผลของรุ่น 2")]


def body(md, figs, updated):
    out, figs = [], iter(figs)
    skipping = False      # ข้อความและตารางสำรองที่ตัวส่งออกแนบมาแทนกราฟ
    for b in re.split(r"\n\s*\n", md.strip()):
        lines = b.strip().splitlines()
        if b.startswith("*Chart:"):
            out.append(next(figs)); skipping = True; continue
        if skipping and (b.startswith("ร้อยละของ") or b.startswith("|")):
            skipping = not b.startswith("|"); continue
        skipping = False
        if "@" in b and re.match(r"\d+ ", b):
            out.append(f'<p class="dim">อัปเดต {html.escape(updated)}</p>')
        elif m := re.match(r"(#+) (.*)", b):
            n = len(m[1]); out.append(f"<h{n}>{inline(m[2])}</h{n}>")
        elif b.startswith("|"):
            rows = [[inline(c.strip()) for c in re.split(r"(?<!\\)\|", l.strip())[1:-1]] for l in lines]
            out.append('<div class="wide"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in rows[0]) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[2:]) + "</tbody></table></div>")
        elif re.match(r"(-|\*|\d+\.) ", b):
            tag = "ol" if b[0].isdigit() else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(re.sub(r'^(-|[*]|[0-9]+[.]) +', '', l.strip()))}</li>" for l in lines if l.strip()) + f"</{tag}>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    if next(figs, None):
        raise SystemExit("จำนวนกราฟในรายงานไม่ตรงกับที่วาดได้")
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("md", type=Path)
    ap.add_argument("--updated", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    main = body(a.md.read_text(encoding="utf-8"), charts(Path(__file__).resolve().parent / "results/v2-limit10"), a.updated)
    title = re.search(r"<h1>(.*?)</h1>", main)[1]
    a.out.write_text(f'<!DOCTYPE html>\n<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{CSS}</style></head><body><main>\n{main}\n</main></body></html>\n', encoding="utf-8")
