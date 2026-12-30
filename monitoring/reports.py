"""เมนูรายงาน: หาไฟล์รายงานในโฟลเดอร์ loan-sim แล้วแปลงเป็นหน้า HTML ที่เปิดได้โดยไม่ต้องล็อกอิน
รายงานใหม่ที่ชื่อเข้ากับแบบใน SOURCES จะขึ้นเมนูเอง ซ่อนรายงานได้ที่ reports_hide ใน config.json"""
import html, json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = {"v6_current": "โลก v6 เศรษฐกิจปัจจุบัน", "v6_normal": "โลก v6 เศรษฐกิจปกติ", "v6_recession": "โลก v6 เศรษฐกิจถดถอย", "v5_current": "โลก v5 เศรษฐกิจปัจจุบัน", "v5_normal": "โลก v5 เศรษฐกิจปกติ", "v5_recession": "โลก v5 เศรษฐกิจถดถอย", "v4_current": "โลก v4 เศรษฐกิจปัจจุบัน", "v4_normal": "โลก v4 เศรษฐกิจปกติ", "v4_recession": "โลก v4 เศรษฐกิจถดถอย", "v3_current": "โลก v3 เศรษฐกิจปัจจุบัน", "v3_normal": "โลก v3 เศรษฐกิจปกติ", "v3_recession": "โลก v3 เศรษฐกิจถดถอย", "v2_1": "โลก v2.1", "v2": "โลก v2"}


VARIANTS = {"v7-lenient": "รุ่น 7 แบบผ่อนเกณฑ์กลัวไม่จ่าย", "v7-old-officer": "รุ่น 6 ในโลกจำลองของรุ่น 7"}


def version(name):
    if name in VARIANTS:
        return VARIANTS[name]
    m = re.fullmatch(r"v(\d+)(?:-limit(\d+))?", name)
    return f"รุ่น {m[1]}" + (f" เพดานสงสัยผิด {int(m[2])}%" if m[2] else "") if m else name


def run_name(name):
    return f"{RUNS.get(name.split('-')[0], 'โลก v1')} ({name})"


# กลุ่ม, แบบชื่อไฟล์, ชื่อที่แสดง (จากชื่อโฟลเดอร์ที่ตรงกับ *)
SOURCES = [
    ("ผลวิเคราะห์", "analysis/report.html", lambda n: "วิเคราะห์ 3 แกน: ทุจริตที่ผ่าน ที่ไม่ผ่าน และสุจริตที่ถูกสงสัย"),
    ("ผลวิเคราะห์", "analysis/results/*/report.md", lambda n: "ตาราง 3 แกน " + version(n)),
    ("การแข่งขันของ Agent", "agents/results/*/report.html", lambda n: "ผลแข่งขัน Agent " + version(n)),
    ("การแข่งขันของ Agent", "agents/results/report.html", lambda n: "ผลแข่งขัน Agent รุ่น 1"),
    ("เศรษฐกิจและเกณฑ์สินเชื่อ", "simulation/ECONOMY_TH.md", lambda n: "เศรษฐกิจไทยที่ใช้ในโลกจำลอง: แหล่งข้อมูลและสมมติฐาน"),
    ("เศรษฐกิจและเกณฑ์สินเชื่อ", "simulation/RULES_TH.md", lambda n: "เกณฑ์สินเชื่อที่ใช้ในโลกจำลอง"),
    ("รายละเอียดการปลอม (เจ้าหน้าที่ใช้กฎตายตัว)", "simulation/runs/*/falsification_report.md", lambda n: "อะไรปลอม และทำไมถึงผ่าน: " + run_name(n)),
    ("ผลรันระบบจำลอง (เจ้าหน้าที่ใช้กฎตายตัว)", "simulation/runs/*/report.md", run_name),
]


def find(root, hide=()):
    out = []
    for group, pattern, title in SOURCES:
        got = []
        for p in Path(root).glob(pattern):
            rel, star = p.relative_to(root), pattern.split("/").index("*") if "*" in pattern else None
            name = rel.parts[star] if star is not None else ""
            if str(rel) in hide:
                continue
            slug = re.sub(r"[^a-z0-9]+", "-", str(rel.with_suffix("")).lower().replace("results/", "").replace("/report", "")).strip("-")
            day = datetime.fromtimestamp(p.stat().st_mtime, timezone(timedelta(hours=7))).date().isoformat()
            got.append({"id": "r-" + slug, "group": group, "title": title(name), "date": day, "path": p})
        out += sorted(got, key=lambda r: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", r["id"])], reverse=True)
    return out


def words():
    """คำแปลรหัสชุดเดียวกับหน้าหลัก"""
    s = (HERE / "web/app.js").read_text(encoding="utf-8").split("Object.assign(TH, {")
    return {**dict(re.findall(r"(\w+): '([^']+)'", s[0])), **dict(re.findall(r'"([A-Z_]+)": "([^"]+)"', s[1])),
            "type": "วิธี", "n": "จำนวน", "rate": "อัตราผ่าน", "low": "ต่ำสุด", "high": "สูงสุด", "rate_alone": "ผ่านเมื่อใช้วิธีเดียว",
            "credit_bureau": "เครดิตบูโร", "internal_duplicate_search": "ค้นใบสมัครซ้ำ", "registry_lookup": "ตรวจทะเบียนทรัพย์", "identity_check": "ตรวจตัวตน",
            "employer_callback": "โทรถามนายจ้าง", "income_crosscheck": "ตรวจรายได้ไขว้", "second_appraisal": "ประเมินราคาซ้ำ", "field_visit": "ลงพื้นที่", "previous_owner_check": "สอบถามเจ้าของเดิม", "income_issuer_check": "ถามผู้ออกเอกสารรายได้"}


def markdown(text, tr):
    """Markdown เท่าที่รายงานใช้: หัวข้อ ตาราง รายการ ลิงก์ ตัวหนา โค้ด"""
    def inline(s):
        s = html.escape(s)
        keep = []

        def code(m):
            keep.append(f"<code>{m[1]}</code>")
            return f"\0{len(keep) - 1}\0"
        s = re.sub(r"`([^`]+)`", code, s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
        s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)   # ลิงก์ไปไฟล์ในเครื่องเปิดจากหน้านี้ไม่ได้
        return re.sub("\0(\\d+)\0", lambda m: keep[int(m[1])], s)

    def cell(s):
        s = s.strip()
        for sep, join in (("+", " + "), (",", ", ")):
            parts = [p.strip() for p in s.strip("`").split(sep)]
            if all(p in tr for p in parts):
                return inline(join.join(tr[p] for p in parts))
        return inline(s)

    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        s = lines[i]
        if s.startswith("```"):
            j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("```")), len(lines))
            out.append("<pre>" + html.escape("\n".join(lines[i + 1:j])) + "</pre>")
            i = j + 1
        elif m := re.match(r"(#{1,4}) (.+)", s):
            out.append(f"<h{len(m[1])}>{inline(m[2])}</h{len(m[1])}>")
            i += 1
        elif s.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\|[\s:|-]+\|?", lines[i + 1].strip()):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([cell(c) for c in lines[i].strip().strip("|").split("|")])
                i += 1
            right = [all(re.match(r"^[\s−-]*[\d.,]+", r[k]) for r in rows[2:] if k < len(r) and r[k]) for k in range(len(rows[0]))]
            tag = lambda t, r: "<tr>" + "".join(f"<{t}{' class=num' if k < len(right) and right[k] else ''}>{c}</{t}>" for k, c in enumerate(r)) + "</tr>"
            out.append(f"<div class=scroll><table><thead>{tag('th', rows[0])}</thead><tbody>{''.join(tag('td', r) for r in rows[2:])}</tbody></table></div>")
        elif re.match(r"\s*[-*] ", s):
            items = []
            while i < len(lines) and re.match(r"\s*[-*] |\s+\S", lines[i]):
                m = re.match(r"\s*[-*] (.*)", lines[i])
                if m:
                    items.append(m[1])
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
        else:
            if s.strip():
                out.append(f"<p>{inline(s)}</p>")
            i += 1
    return "\n".join(out)


PAGE = """<!DOCTYPE html><html lang="th"><head><meta charset="utf-8"><title>%s</title><meta name="viewport" content="width=device-width, initial-scale=1"><style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#1a1a19);--ink:light-dark(#141414,#efefec);--dim:light-dark(#5f5f5b,#a5a5a0);--line:light-dark(#d8d8d4,#3b3b38);--plane:light-dark(#ecece9,#262624)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}*{box-sizing:border-box;min-width:0}
body{margin:0;padding:16px;background:var(--bg);color:var(--ink);font:16px/1.6 "Noto Sans Thai","Leelawadee UI",Thonburi,Loma,system-ui,sans-serif;max-width:1000px}
h1{font-size:26px;line-height:1.35;font-weight:500;margin:0 0 12px}h2{font-size:20px;font-weight:500;margin:32px 0 8px}h3{font-size:17px;margin:24px 0 4px}p,li{max-width:80ch}ul{padding-left:22px}a{color:inherit;text-underline-offset:3px}
.scroll{overflow-x:auto}table{border-collapse:collapse;font-size:14px;width:100%%}th{text-align:left;font-weight:500;color:var(--dim)}th,td{padding:7px 14px 7px 0;border-bottom:1px solid var(--line);vertical-align:top}.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
code{background:var(--plane);padding:1px 4px;border-radius:3px;font-size:.92em;overflow-wrap:anywhere}pre{background:var(--plane);padding:12px;overflow-x:auto;font-size:14px}
</style><script>if(/^#(light|dark)$/.test(location.hash))document.documentElement.dataset.theme=location.hash.slice(1)</script></head><body>
%s
</body></html>"""


def render(r):
    text = r["path"].read_text(encoding="utf-8")
    return text if r["path"].suffix == ".html" else PAGE % (html.escape(r["title"]), markdown(text, words()))


def index(items):
    return [{k: r[k] for k in ("id", "group", "title", "date")} for r in items]


def export(items, dest):
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("*.*"):
        old.unlink()
    for r in items:
        (dest / (r["id"] + ".html")).write_text(render(r), encoding="utf-8")
    (dest / "index.json").write_text(json.dumps(index(items), ensure_ascii=False, indent=1), encoding="utf-8")
