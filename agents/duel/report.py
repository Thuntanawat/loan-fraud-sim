"""Writes report.html in the state folder: win rates over time, readable offline."""
import html
import json
import os

NAMES = {"income_inflation": "แจ้งรายได้เกินจริง", "occupation_fabrication": "แจ้งอาชีพเท็จ", "document_forgery": "เอกสารถูกแก้ไข",
         "collateral_overvaluation": "ประเมินหลักประกันสูงเกิน", "condition_misrepresentation": "ปิดบังสภาพทรัพย์",
         "double_pledge": "ยื่น 2 สาขาพร้อมกัน", "ownership_fraud": "ไม่ใช่เจ้าของ/ติดภาระ", "identity_misuse": "ใช้ตัวตนผู้อื่น",
         "nominee_borrower": "กู้แทนผู้อื่น", "debt_concealment": "ปิดบังหนี้เดิม",
         "loan_stacking": "กู้ซ้อนหลายสาขา", "appraiser_collusion": "ผู้ประเมินร่วมมือ", "employer_collusion": "นายจ้างร่วมมือ",
         "staged_income": "สร้างประวัติรายได้", "strategic_default": "จ่ายไม่กี่งวดแล้วทิ้งหนี้",
         "vehicle_ring": "ขบวนการให้ยืมรถมาจำนำ"}
WAYS = {"policy": "เลือกจากที่เรียนรู้", "repeat": "ใช้แผนเดิมที่เคยผ่าน", "mutate": "ดัดแปลงแผนที่เคยผ่าน", "cross": "ผสมสองแผน", "invent": "คิดแผนใหม่"}
CUST = {"random": "สุ่ม ไม่เรียนรู้", "learning": "รุ่น 1", "inventive": "รุ่น 3 คิดแผนใหม่ มีรางวัล", "motivated": "รุ่น 6 มิจฉาชีพและคนเดือดร้อน"}
OFF = {"fixed_rules": "กฎคงที่", "learning": "รุ่น 1 คะแนนเสี่ยง", "rule_maker": "รุ่น 2 สร้างกฎเอง", "rewarded": "รุ่น 3 มีรางวัล", "preventive": "รุ่น 4 ป้องกันเชิงรุก", "prudent": "รุ่น 5 กันหนี้เสียด้วย", "adaptive": "รุ่น 6 ปรับตัวตาม KPI", "growing": "รุ่น 7 เร่งยอดอย่างระวัง"}
KPI = {"fraud_slipped": "ทุจริตที่ผ่านอนุมัติ", "good_turned_away": "คนสุจริตที่เข้าเกณฑ์แต่ถูกปฏิเสธ",
       "false_suspicion": "คนสุจริตที่เข้าเกณฑ์แต่ถูกคิดว่าทุจริต", "good_customers_served": "คนสุจริตที่ได้กู้และผ่อนได้ดี", "bad_debt_early": "สินเชื่อที่เป็นหนี้เสียใน 6 เดือน"}
WHO = {"professional": "มิจฉาชีพ", "in_need": "คนทั่วไปที่เดือดร้อน"}
PHASES = {"normal": "ปกติ", "current": "ปัจจุบัน (ของแพง)", "recession": "ถดถอย", "recovery": "ฟื้นตัว"}
SITUATIONS = {"normal": "เศรษฐกิจปกติ", "recession": "เศรษฐกิจถดถอย", "recession_no_motive": "ถดถอย แต่ลูกค้าไม่มีแรงกดดัน",
              "start_fresh": "เริ่มเรียนรู้ใหม่", "carry_on": "เรียนรู้ต่อจากรุ่นก่อน"}

PAGE = """<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ผลการแข่งขัน ลูกค้าทุจริตกับเจ้าหน้าที่สินเชื่อ</title><style>
:root{color-scheme:light;--bg:#fff;--ink:#191919;--dim:#666;--grid:#e6e6e6;--c1:#257de0;--c2:#f47230}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#191919;--ink:#efefef;--dim:#9c9c9c;--grid:#333;--c1:#338ced;--c2:#e76624}}
body{background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,"Noto Sans Thai",sans-serif;max-width:960px;margin:0 auto;padding:24px 16px}
h1{font-size:24px;line-height:1.35;margin:0 0 4px}h2{font-size:18px;margin:36px 0 4px}p{margin:4px 0 12px}.dim{color:var(--dim);font-size:14px}
svg{width:100%;height:auto;display:block}svg text{fill:var(--dim);font-size:12px}.key{display:inline-block;width:16px;height:3px;border-radius:2px;margin:0 6px 4px 0}
.leg span{margin-right:18px}.multi{display:grid;grid-template-columns:repeat(auto-fill,minmax(165px,1fr));gap:18px 14px}.multi b{font-weight:500;font-size:14px;display:block}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:6px 8px;border-bottom:1px solid var(--grid);font-weight:400}
th{color:var(--dim)}td:first-child,th:first-child{text-align:left}.wide{overflow-x:auto}h3{font-size:15px;font-weight:500;margin:18px 0 4px}.words td{vertical-align:top}.words td:nth-child(2),.words th:nth-child(2),.words td:nth-child(n+5),.words th:nth-child(n+5){text-align:left}.words td:nth-child(3),.words td:nth-child(4){white-space:nowrap}
#tip{position:fixed;pointer-events:none;background:var(--bg);border:1px solid var(--grid);border-radius:6px;padding:6px 10px;font-size:13px;display:none}
</style></head><body>BODY<div id="tip"></div><script>
const D=DATA,s=document.getElementById('main'),t=document.getElementById('tip'),x=document.getElementById('cross');
s.addEventListener('pointermove',e=>{const r=s.getBoundingClientRect(),u=(e.clientX-r.left)/r.width*900;
const i=Math.max(0,Math.min(D.length-1,Math.round((u-48)/(840-48)*(D.length-1)))),d=D[i],X=48+(840-48)*i/Math.max(1,D.length-1);
x.setAttribute('x1',X);x.setAttribute('x2',X);x.style.display='';t.style.display='block';
t.textContent='ใบสมัครที่ '+d[0].toLocaleString()+' · ทุจริตผ่าน '+(d[1]*100).toFixed(1)+'% · ปฏิเสธผิดคน '+(d[2]*100).toFixed(1)+'%';
t.style.left=Math.min(innerWidth-t.offsetWidth-8,e.clientX+12)+'px';t.style.top=(e.clientY+14)+'px'});
s.addEventListener('pointerleave',()=>{t.style.display='none';x.style.display='none'});</script></body></html>"""


def group(rows, types, most=120):
    size = max(1, -(-len(rows) // most))
    out = []
    for i in range(0, len(rows), size):
        g = rows[i:i + size]
        s = lambda k: sum(r[k] for r in g)
        fraud = max(1, s("fraud"))
        out.append({"cases": g[-1]["total_cases"], "win": s("fraud_approved") / fraud,
                    "wrong": s("false_alarm") / max(1, s("honest_eligible")),
                    "used": {t: sum(r["used"].get(t, 0) for r in g) / fraud for t in types}})
    return out


def path(vals, x0, x1, y0, y1, top):
    n = max(1, len(vals) - 1)
    return "M" + "L".join(f"{x0 + (x1 - x0) * i / n:.1f},{y1 - (y1 - y0) * min(v, top) / top:.1f}" for i, v in enumerate(vals))


def main_chart(pts, limit):
    top = min(1, max(.2, -(-max(p["win"] for p in pts) * 10 // 1) / 10))
    y = lambda v: 300 - 280 * v / top
    o = ['<svg id="main" viewBox="0 0 900 335" role="img" aria-label="อัตราชนะตามเวลา">']
    for i in range(round(top * 10) + 1):
        o.append(f'<line x1="48" x2="840" y1="{y(i / 10):.1f}" y2="{y(i / 10):.1f}" stroke="var(--grid)"/><text x="40" y="{y(i / 10) + 4:.1f}" text-anchor="end">{i * 10}%</text>')
    o.append(f'<line x1="48" x2="840" y1="{y(limit):.1f}" y2="{y(limit):.1f}" stroke="var(--dim)" stroke-width="1.5" stroke-dasharray="6 4"/>')
    for k, c in (("wrong", 2), ("win", 1)):
        v = [p[k] for p in pts]
        o.append(f'<path d="{path(v, 48, 840, 20, 300, top)}" fill="none" stroke="var(--c{c})" stroke-width="2" stroke-linejoin="round"/>'
                 f'<circle cx="840" cy="{y(min(v[-1], top)):.1f}" r="4" fill="var(--c{c})" stroke="var(--bg)" stroke-width="2"/>'
                 f'<text x="850" y="{y(min(v[-1], top)) + 4:.1f}" style="fill:var(--ink)">{v[-1]:.0%}</text>')
    for i in range(5):
        j = round((len(pts) - 1) * i / 4)
        o.append(f'<text x="{48 + 792 * i / 4:.0f}" y="322" text-anchor="{"end" if i == 4 else "middle" if i else "start"}">{pts[j]["cases"]:,}</text>')
    return "".join(o) + '<line id="cross" y1="20" y2="300" stroke="var(--dim)" style="display:none"/></svg>'


def exam_chart(lines):
    """Lines of (cases, share blocked, color, name). Same questions every time, so a rising line is the officer getting better."""
    last = max(p[-1][0] for p, c, name in lines)
    floor = min(.5, min(v for p, c, name in lines for _, v in p) // .1 / 10)
    x = lambda c: 48 + 640 * c / last
    y = lambda v: 260 - 240 * (v - floor) / (1 - floor)
    o = ['<svg viewBox="0 0 900 295" role="img" aria-label="ผลสอบของเจ้าหน้าที่ตามเวลา">']
    for i in range(round(floor * 10), 11):
        o.append(f'<line x1="48" x2="688" y1="{y(i / 10):.1f}" y2="{y(i / 10):.1f}" stroke="var(--grid)"/><text x="40" y="{y(i / 10) + 4:.1f}" text-anchor="end">{i * 10}%</text>')
    for p, c, name in lines:
        o.append(f'<path d="M{"L".join(f"{x(n):.1f},{y(v):.1f}" for n, v in p)}" fill="none" stroke="var(--c{c})" stroke-width="2" stroke-linejoin="round"/>')
        o += [f'<circle cx="{x(n):.1f}" cy="{y(v):.1f}" r="4" fill="var(--c{c})" stroke="var(--bg)" stroke-width="2"><title>{name} ใบสมัครที่ {n:,}: {v:.1%}</title></circle>' for n, v in p]
        o.append(f'<text x="698" y="{y(p[-1][1]) + 4:.1f}" style="fill:var(--ink)">{p[-1][1]:.0%} {name}</text>')
    p = lines[0][0]
    o += [f'<text x="{x(n):.0f}" y="282" text-anchor="middle">{n:,}</text>' for n, _ in p[::max(1, len(p) // 5)]]
    return "".join(o) + "</svg>"


def loans_part(rows, before, env):
    """Loans granted in each phase of the economy, and what became of them."""
    groups = []
    for r in rows:
        phase = max(r["phases"], key=r["phases"].get) if r.get("phases") else None
        if not groups or groups[-1][0] != phase:
            groups.append((phase, []))
        groups[-1][1].append(r)
    s = lambda g, k: sum(r[k] for r in g)
    share = lambda g, a, c: f"{s(g, a) / max(1, s(g, c)):.1%}"
    half = rows[len(rows) // 2:]
    b = [f'<h2>สินเชื่อที่อนุมัติในครึ่งหลังกลายเป็นหนี้เสีย {share(half, "defaults", "loans")}</h2>'
         '<p class="dim">หนี้เสีย = ค้างครบ 3 งวดภายใน 36 เดือน ผลนี้รู้หลังอนุมัติหลายเดือน เจ้าหน้าที่ไม่เห็นตอนตัดสิน · ตั้งใจเบี้ยว = มีเงินแต่เลิกจ่าย · ผ่อนไม่ไหว = รายได้ไม่พอ</p>'
         "<div class=wide><table><tr><th>ช่วงเศรษฐกิจ</th><th>ใบสมัครสะสม</th><th>ทุจริตผ่าน</th><th>หนี้เสีย</th><th>ตั้งใจเบี้ยว</th><th>ผ่อนไม่ไหว</th><th>คนสุจริตที่เป็นหนี้เสีย</th><th>เงินที่สูญต่อเงินปล่อยกู้</th><th>กันคนที่จะเป็นหนี้เสีย</th><th>ปฏิเสธคนที่จะจ่ายครบ</th></tr>"]
    for phase, g in groups:
        b.append(f'<tr><td>{PHASES.get(phase, phase)}</td><td>{g[-1]["total_cases"]:,}</td><td>{share(g, "fraud_approved", "fraud")}</td><td>{share(g, "defaults", "loans")}</td>'
                 f'<td>{share(g, "defaults_strategic", "loans")}</td><td>{share(g, "defaults_hardship", "loans")}</td><td>{share(g, "defaults_honest", "loans_honest")}</td>'
                 f'<td>{share(g, "credit_loss_thb", "lent_thb")}</td><td>{share(g, "bad_payers_refused", "bad_payers")}</td><td>{share(g, "good_payers_refused", "good_payers")}</td></tr>')
    b.append('</table></div><p class="dim">สองคอลัมน์ขวานับเฉพาะคนที่ผ่านเกณฑ์ปกติและไม่ถูกสงสัยว่าทุจริต</p>')
    who = {}
    for r in half:
        for k, v in r["by_who"].items():
            n = who.setdefault(k, [0, 0, 0])
            n[0], n[1], n[2] = n[0] + v["attempts"], n[1] + v["wins"], n[2] + v["illicit_thb"]
    if who:
        b.append("<h2>ใครทุจริต</h2><div class=wide><table><tr><th>ลูกค้า</th><th>ครั้งที่ยื่น</th><th>ผ่าน</th><th>เงินที่ได้เกินสิทธิ์ต่อครั้งที่ยื่น (บาท)</th></tr>")
        b += [f"<tr><td>{WHO[k]}</td><td>{n[0]:,}</td><td>{n[1] / max(1, n[0]):.1%}</td><td>{n[2] / max(1, n[0]):,.0f}</td></tr>" for k, n in sorted(who.items(), reverse=True)]
        b.append("</table></div>")
    if before and before["cases"]:
        b.append(f'<h2>ทำต่อจากการรันก่อน: รวม {before["cases"] + rows[-1]["total_cases"]:,} ใบสมัคร</h2><div class=wide><table><tr><th>การรัน</th><th>ใบสมัคร</th><th>ตัวจำลอง</th></tr>')
        b += [f'<tr><td>{html.escape(x["run"])}</td><td>{x["cases"]:,}</td><td>{html.escape(x["environment"])}</td></tr>' for x in before["runs"]]
        b.append(f'<tr><td>การรันนี้</td><td>{rows[-1]["total_cases"]:,}</td><td>{html.escape(env)}</td></tr></table></div>'
                 '<p class="dim">ความรู้ของทั้งสองฝ่ายต่อเนื่องกัน แต่อัตราของการรันที่ใช้ตัวจำลองต่างกันเทียบกันตรง ๆ ไม่ได้</p>')
    return b


CHECKS = {"identity_check": "ตรวจตัวตน", "registry_lookup": "ตรวจทะเบียน", "second_appraisal": "ประเมินซ้ำ", "field_visit": "ลงพื้นที่",
          "employer_callback": "โทรถามนายจ้าง", "income_crosscheck": "ตรวจรายได้ไขว้", "credit_bureau": "เครดิตบูโร", "internal_duplicate_search": "ค้นใบซ้ำ",
          "previous_owner_check": "ถามเจ้าของเดิม", "income_issuer_check": "ถามผู้ออกเอกสารรายได้"}
HOW = {"not_run": "ไม่ได้ตรวจ", "missed": "ตรวจแล้วไม่พบ", "inconclusive": "สรุปไม่ได้", "caught": "พบ"}


def falsified(rows, state):
    """Counts of what was false, from the windows, or from falsified.json for a run made before windows had them."""
    out = {}
    for r in rows:
        for k, v in r.get("falsified", {}).items():
            n = out.setdefault(k, {"n": 0, "approved": 0, "gaps": {}, "checks": {}})
            n["n"], n["approved"] = n["n"] + v["n"], n["approved"] + v["approved"]
            for g, c in v["gaps"].items():
                n["gaps"][g] = n["gaps"].get(g, 0) + c
            for check, seen in v["checks"].items():
                m = n["checks"].setdefault(check, {})
                for how, c in seen.items():
                    m[how] = m.get(how, 0) + c
    path = os.path.join(state, "falsified.json")
    if not out and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            out = json.load(f)
    return out


def falsified_part(found, world):
    if not found:
        return []
    from .loansim_env import falsification as names
    b = ['<h2>ทุจริตที่ผ่านอนุมัติ: อะไรเท็จ และเท็จแบบไหน</h2>'
         '<p class="dim">นับทั้งการรัน หนึ่งใบสมัครมีของเท็จได้หลายอย่าง · เป็นการจำแนกเคสในโลกจำลอง ไม่มีเอกสารจริงและไม่มีวิธีทำ · "ทำไมถึงไม่ถูกจับ" นับเฉพาะใบที่อนุมัติ</p>']
    for doc, title in ((True, "เอกสารที่เท็จ"), (False, "กลโกงที่ไม่ต้องมีเอกสารเท็จ")):
        some = sorted((x for x in found.items() if (x[0].split("|")[0] in names.DOCUMENT_ITEMS) == doc), key=lambda x: -x[1]["approved"])
        b.append(f"<h3>{title}</h3><div class=wide><table class=words><tr><th>สิ่งที่เท็จ</th><th>เท็จแบบไหน</th><th>พบ (ใบ)</th><th>ผ่านอนุมัติ</th><th>ทำไมถึงไม่ถูกจับ</th><th>การตรวจที่จับได้ ในใบที่ผ่าน</th></tr>")
        for k, v in some:
            item, method = k.split("|")
            total = max(1, v["approved"])
            why = "<br>".join(f"{names.GAPS[g]} {c / total:.0%}" for g, c in sorted(v["gaps"].items(), key=lambda x: -x[1]))
            tests = "<br>".join(f"{CHECKS.get(c, c)}: " + ", ".join(f"{HOW[h]} {n / sum(seen.values()):.0%}" for h, n in sorted(seen.items(), key=lambda x: -x[1]))
                                for c, seen in v["checks"].items())
            b.append(f'<tr><td>{names.ITEMS[item]}</td><td>{names.METHODS[method]}</td><td>{v["n"]:,}</td><td>{v["approved"]:,} ({v["approved"] / v["n"]:.0%})</td><td>{why or "–"}</td><td>{tests or "–"}</td></tr>')
        b.append("</table></div>")
    if world.split("-")[-1].startswith(("v1", "v2", "v3")):
        b.append('<p class="dim">ในตัวจำลองรุ่นนี้ แผนที่เลือก "แก้เอกสาร" ร่วมกับกลโกงที่ไม่ต้องใช้เอกสารเท็จ มักไม่มีเอกสารใดเปลี่ยนจริง ตารางจึงนับเฉพาะของที่เท็จจริง ๆ</p>')
    return b


def book_part(rows):
    """What the lender wants from the officer: more good customers, fewer wrongly suspected, fewer bad debts."""
    if "good_served" not in rows[-1]:
        return []
    s = lambda g, k: sum(r[k] for r in g)
    n = len(rows)
    parts = [rows[n * i // 4:n * (i + 1) // 4] for i in range(4)] if n >= 8 else [rows]
    line = lambda name, f: f"<tr><td>{name}</td>" + "".join(f"<td>{f(g)}</td>" for g in parts) + "</tr>"
    share = lambda a, c: lambda g: f"{s(g, a) / max(1, s(g, c)):.1%}"
    return ["<h2>ยอดปล่อยกู้และคุณภาพลูกค้า</h2><div class=wide><table><tr><th></th>" + "".join(f'<th>ถึงใบที่ {g[-1]["total_cases"]:,}</th>' for g in parts) + "</tr>",
            line("ยอดปล่อยกู้ต่อ 1,000 ใบสมัคร (ล้านบาท)", lambda g: f'{s(g, "lent_thb") / s(g, "cases") / 1000:,.1f}'),
            line("สินเชื่อต่อ 1,000 ใบสมัคร", lambda g: f'{s(g, "loans") / s(g, "cases") * 1000:,.0f}'),
            line("คนสุจริตที่ได้กู้และผ่อนได้ดี", share("good_served", "honest")), line("คนสุจริตที่ถูกคิดว่าทุจริต", share("false_alarm", "honest_eligible")),
            line("หนี้เสีย", share("defaults", "loans")), line("ทุจริตที่ผ่าน", share("fraud_approved", "fraud")),
            line("เสนอวงเงินต่ำลง (ใบ)", lambda g: f'{s(g, "offers_made"):,}'), line("ลูกค้าไม่รับข้อเสนอ", share("offers_declined", "offers_made")),
            line("หนี้เสียของวงเงินที่ลดลง", share("smaller_defaults", "smaller")), "</table></div>"]


def kpi_part(rows, targets):
    """Every month of the run (a few windows together) against the officer's targets."""
    from .engine import kpi, met as reached
    n = targets["windows"]
    months = [(rows[i + n - 1], kpi(rows[i:i + n], targets)) for i in range(0, len(rows) - n + 1, n)] if "kpi" in rows[-1] else []
    if not months:
        return []
    met = lambda m: all(map(reached, m))
    later = months[len(months) // 2:]
    b = [f'<h2>KPI ของเจ้าหน้าที่: ครึ่งหลังผ่านครบทุกข้อ {sum(met(m) for _, m in later)} จาก {len(later)} เดือน</h2>'
         '<p class="dim">หนึ่งเดือนคือราว 3,000 ใบสมัคร ตัวเลขนี้ใช้เฉลยเพื่อรายงาน เจ้าหน้าที่ประเมินตัวเองได้จากผลตรวจย้อนหลังเท่านั้น · เป้าเป็นค่าที่ตั้งขึ้นเอง ปรับได้</p>'
         "<div class=wide><table><tr><th>ตัวชี้วัด</th><th>เป้า</th><th>เฉลี่ยครึ่งแรก</th><th>เฉลี่ยครึ่งหลัง</th><th>เดือนที่ผ่านในครึ่งหลัง</th></tr>"]
    first = months[:len(months) // 2] or months
    for i, x in enumerate(months[0][1]):
        avg = lambda g: sum(m[i]["value"] for _, m in g) / len(g)
        b.append(f'<tr><td>{KPI[x["name"]]}</td><td>{"ไม่เกิน" if x["direction"] == "max" else "อย่างน้อย"} {x["target"]:.0%}</td><td>{avg(first):.1%}</td><td>{avg(later):.1%}</td><td>{sum(reached(m[i]) for _, m in later)} จาก {len(later)}</td></tr>')
    b.append("</table></div>")
    return b


def officer(row):
    return OFF[row["officer"]] + (" (แบบไม่ปรับตัว)" if row.get("scenario") == "never_adapts" else "")


def situations_part(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        table = json.load(f)
    main = [r for r in table if r["scenario"] in ("normal", "recession", "recession_no_motive")]
    b = []
    if main:
        b.append(f'<h2>เศรษฐกิจเปลี่ยนผลอย่างไร</h2><p class="dim">ลูกค้าและเจ้าหน้าที่รุ่นล่าสุดทั้งคู่ · เฉลี่ย {main[0]["seeds"]} ชุดสุ่ม ชุดละ {main[0]["cases_each"]:,} ใบสมัคร วัดครึ่งหลัง · วงเล็บคือช่วงต่ำสุด–สูงสุด</p>'
                 "<div class=wide><table><tr><th>สถานการณ์</th><th>ใบสมัครที่ทุจริต</th><th>ทุจริตผ่าน</th><th>หนี้เสีย</th><th>คนสุจริตที่เป็นหนี้เสีย</th><th>เงินที่ได้เกินสิทธิ์ต่อครั้งที่ยื่น (บาท)</th></tr>")
        for r in main:
            b.append(f'<tr><td>{SITUATIONS[r["scenario"]]}</td><td>{r["fraud_share"]:.0%}</td>'
                     + "".join(f'<td>{r[k]:.1%} ({r[k + "_min"]:.1%}–{r[k + "_max"]:.1%})</td>' for k in ("customer_win_rate", "default_rate", "default_rate_honest"))
                     + f'<td>{r["illicit_thb_per_attempt"]:,.0f}</td></tr>')
        b.append("</table></div>")
    pair = [r for r in table if r["scenario"] in ("start_fresh", "carry_on")]
    if len(pair) == 2:
        n = pair[0]["cases_each"] // 5
        b.append(f'<h2>เริ่มใหม่ เทียบกับเรียนรู้ต่อ</h2><p class="dim">ทุจริตที่ผ่าน และในวงเล็บคือคนสุจริตที่ถูกสงสัยผิด แยกตามช่วงละ {n:,} ใบสมัคร</p><div class=wide><table><tr><th></th>'
                 + "".join(f"<th>ถึงใบที่ {n * (i + 1):,}</th>" for i in range(5)) + "</tr>")
        for r in pair:
            avg = lambda i, k: sum(x["fifths"][i][k] for x in r["runs"]) / len(r["runs"])
            b.append(f'<tr><td>{SITUATIONS[r["scenario"]]}</td>' + "".join(f'<td>{avg(i, "customer_win_rate"):.1%} ({avg(i, "false_alarm_rate"):.1%})</td>' for i in range(5)) + "</tr>")
        b.append("</table></div>")
    return b


def write_report(state):
    with open(os.path.join(state, "metrics.jsonl"), encoding="utf-8") as f:
        rows = [json.loads(x) for x in f]
    if len(rows) < 2:
        raise SystemExit("not enough finished windows yet")
    with open(os.path.join(state, "checkpoint.json"), encoding="utf-8") as f:
        saved = json.load(f)
    boss = saved["config"]["officer"]
    if boss["kind"] == "growing": boss = {**boss, **boss["growth"]}
    limit, env, pts = boss["max_false_alarm_rate"], saved["duel"]["env"], None
    types = list(rows[-1]["customer_uses"])
    pts = group(rows, types)
    tail = rows[len(rows) // 2:]
    s = lambda k: sum(r[k] for r in tail)
    win, wrong = s("fraud_approved") / max(1, s("fraud")), s("false_alarm") / max(1, s("honest_eligible"))
    b = [f"<h1>ครึ่งหลังของการรัน เจ้าหน้าที่กันเคสทุจริตได้ {1 - win:.0%} และคิดว่าคนสุจริตเป็นคนทุจริต {wrong:.1%}</h1>",
         f'<p class="dim">{rows[-1]["total_cases"]:,} ใบสมัครจำลอง · ข้อมูลสังเคราะห์ทั้งหมด · ตัวจำลอง: {html.escape(env)}</p>',
         "<h2>ผลแพ้ชนะตามเวลา</h2>",
         '<p class="leg dim"><span><i class="key" style="background:var(--c1)"></i>ใบสมัครทุจริตที่ผ่านอนุมัติ (ลูกค้าชนะ)</span>'
         f'<span><i class="key" style="background:var(--c2)"></i>คนสุจริตที่ถูกคิดว่าทุจริต</span><span>เส้นประ: เพดาน {limit:.0%}</span></p>',
         main_chart(pts, limit), '<p class="dim">แกนนอน: จำนวนใบสมัครสะสม</p>',
         "EXAM", "<h2>ลูกค้าเปลี่ยนวิธีทุจริตไปเรื่อย ๆ</h2>", '<p class="dim">สัดส่วนใบสมัครทุจริตที่ใช้แต่ละวิธี แกนตั้ง 0–100% ตัวเลขคือค่าล่าสุด</p><div class="multi">']
    for t in sorted(types, key=lambda t: -pts[-1]["used"][t]):
        v = [p["used"][t] for p in pts]
        b.append(f'<div><b>{NAMES[t]}</b><svg viewBox="0 0 170 62"><line x1="0" x2="136" y1="56" y2="56" stroke="var(--grid)"/><line x1="0" x2="136" y1="6" y2="6" stroke="var(--grid)"/>'
                 f'<path d="{path(v, 0, 136, 6, 56, 1)}" fill="none" stroke="var(--c1)" stroke-width="2" stroke-linejoin="round"/>'
                 f'<text x="141" y="{60 - 50 * v[-1]:.0f}" style="fill:var(--ink)">{v[-1]:.0%}</text></svg></div>')
    b.append("</div>")
    sat = [r for r in rows if "exam_fraud_blocked_rate" in r]
    b[b.index("EXAM")] = "" if len(sat) < 2 else (
        f'<h2>ผลสอบของเจ้าหน้าที่: เริ่มที่ {sat[0]["exam_fraud_blocked_rate"]:.0%} ล่าสุด {sat[-1]["exam_fraud_blocked_rate"]:.0%}</h2>'
        f'<p class="dim">ข้อสอบชุดเดิมทุกครั้ง {sat[0]["exam_fraud"]:,} ใบทุจริตจากลูกค้าที่ฝึกในการรันอื่น และคนสุจริตที่คุณสมบัติครบ {sat[0]["exam_honest_eligible"]:,} คน เจ้าหน้าที่ไม่ได้เรียนจากข้อสอบ ทุกครั้งวัดที่ความเข้มเท่ากัน คือสงสัยคนสุจริตผิด 8%</p>'
        + exam_chart([([(r["total_cases"], r["exam_fraud_blocked_rate"]) for r in sat], 1, "")]) + '<p class="dim">แกนตั้ง: ใบทุจริตที่กันได้ · แกนนอน: จำนวนใบสมัครสะสมในการรัน</p>')
    if "kpi" in saved["config"]["officer"]:
        b += book_part(rows) + kpi_part(rows, saved["config"]["officer"]["kpi"])
    if any(r.get("loans") for r in rows):
        b += loans_part(rows, saved["duel"].get("before"), env)
    debt = [r for r in rows if "exam_bad_payers_found_rate" in r]
    if len(debt) > 1:
        b.append(f'<h2>ผลสอบเรื่องหนี้เสีย: เริ่มที่ {debt[0]["exam_bad_payers_found_rate"]:.0%} ล่าสุด {debt[-1]["exam_bad_payers_found_rate"]:.0%}</h2>'
                 f'<p class="dim">ในข้อสอบชุดเดียวกัน มีคนที่ผ่านเกณฑ์ปกติแต่จะเป็นหนี้เสีย {debt[-1]["exam_bad_payers"]:,} คน เส้นนี้คือสัดส่วนที่เจ้าหน้าที่ชี้ตัวได้ เมื่อยอมปฏิเสธคนที่จะจ่ายครบ 10% เท่ากันทุกครั้ง ช่วงแรกยังเป็นศูนย์เพราะต้องรอผลการผ่อน 6 เดือน</p>'
                 + exam_chart([([(r["total_cases"], r["exam_bad_payers_found_rate"]) for r in debt], 1, "")]) + '<p class="dim">แกนนอน: จำนวนใบสมัครสะสมในการรัน</p>')
    b += falsified_part(falsified(rows, state), env)
    b += situations_part(os.path.join(state, "economy.json"))
    if "officer_points" in rows[0]:
        t = lambda k: sum(r[k] for r in rows)
        c, o = saved["config"]["customer"], saved["config"]["officer"]
        more = f' กับอีกสูงสุด +{c["reward_size"]:g} ตามจำนวนเงิน (ส่วนของเงินมีค่ามากขึ้นเมื่อเศรษฐกิจกดดัน)' if c.get("reward_size") else ""
        b.append("<h2>คะแนนรางวัล</h2><div class=wide><table><tr><th>ฝ่าย</th><th>ได้คะแนนเมื่อ</th><th>คะแนนสะสม</th><th>ช่วงล่าสุด 1,000 ใบสมัคร</th></tr>"
                 f'<tr><td>ลูกค้า</td><td>ทุจริตผ่าน +{c["reward_approved"]:g} และเพิ่มสูงสุด +{c["reward_illicit"]:g} ตามสัดส่วนเงินที่ได้เกินสิทธิ์{more}</td><td>{t("customer_points"):,.0f}</td><td>{rows[-1]["customer_points"]:,.0f}</td></tr>'
                 f'<tr><td>เจ้าหน้าที่</td><td>บล็อกทุจริต +{o["reward_blocked"]:g} หัก {o["cost_honest_refused"]:g} เมื่อสงสัยคนสุจริตผิด</td><td>{t("officer_points"):,.0f}</td><td>{rows[-1]["officer_points"]:,.0f}</td></tr></table></div>'
                 '<p class="dim">คะแนนของสองฝ่ายใช้คนละเกณฑ์ จึงเทียบกันตรง ๆ ไม่ได้ ให้ดูแนวโน้มของแต่ละฝ่าย</p>')
    ways = {}
    for r in tail:
        for k, n in r.get("ways", {}).items():
            ways[k] = ways.get(k, 0) + n
    if ways:
        b.append(f'<h2>ลูกค้าหาแผนที่ผ่านอนุมัติได้ {rows[-1]["new_combinations_won_so_far"]:,} แบบ</h2><p class="dim">ที่มาของแผนในครึ่งหลัง: '
                 + " · ".join(f"{WAYS[k]} {n / sum(ways.values()):.0%}" for k, n in sorted(ways.items(), key=lambda t: -t[1])) + "</p>")
    rp = os.path.join(state, "rules.json")
    if os.path.exists(rp):
        with open(rp, encoding="utf-8") as f:
            book = json.load(f)
        active = sorted((r for r in book["rules"] if r["state"] == "active"), key=lambda r: -r["trial"]["fraud"])
        made = sum(e["event"] == "trial" for e in book["log"])
        b.append(f"<h2>กฎที่เจ้าหน้าที่สร้างเอง: เสนอ {made} ข้อ ใช้อยู่ {len(active)} ข้อ</h2>"
                 '<p class="dim">ทุกข้อผ่านการทดลองกับเคสที่ตัดสินหลังเสนอกฎ ตัวเลขคือเคสที่กฎจับเพิ่มจากคะแนนเสี่ยงในช่วงทดลอง</p>'
                 + ("<div class=wide><table><tr><th>กฎ: ปฏิเสธเมื่อ</th><th>จับทุจริต</th><th>โดนคนสุจริต</th></tr>" if active else
                    f'<p>กฎ {sum(r["state"] == "advisory" for r in book["rules"])} ข้อที่เคยใช้โดนคนสุจริตมากไป จึงลดเป็นสัญญาณเสริมในคะแนนเสี่ยง</p><div><table>'))
        for r in active:
            b.append(f'<tr><td>{html.escape(r["text"])}</td><td>{r["trial"]["fraud"]:.0f}</td><td>{r["trial"]["honest"]:.0f}</td></tr>')
        b.append("</table></div>")
    ev = os.path.join(state, "evaluation.json")
    if os.path.exists(ev):
        with open(ev, encoding="utf-8") as f:
            table = json.load(f)
        b.append(f'<h2>เทียบเจ้าหน้าที่แต่ละรุ่น</h2><p class="dim">เฉลี่ย {table[0]["seeds"]} ชุดสุ่ม ชุดละ {table[0]["cases_each"]:,} ใบสมัคร (คนละชุดกับกราฟด้านบน) วัดเฉพาะครึ่งหลัง · วงเล็บคือช่วงต่ำสุด–สูงสุด · ตัวจำลอง: {html.escape(table[0]["environment"])}</p>'
                 "<div class=wide><table><tr><th>ลูกค้า</th><th>เจ้าหน้าที่</th><th>ทุจริตผ่านอนุมัติ</th><th>สุจริตถูกสงสัยผิด</th><th>เงินที่ได้เกินสิทธิ์ต่อครั้งที่ยื่น (บาท)</th><th>ค่าตรวจต่อใบสมัคร (บาท)</th></tr>")
        for r in table:
            b.append(f'<tr><td>{CUST[r["customer"]]}</td><td>{officer(r)}</td><td>{r["customer_win_rate"]:.1%} ({r["customer_win_rate_min"]:.1%}–{r["customer_win_rate_max"]:.1%})</td>'
                     f'<td>{r["false_alarm_rate"]:.1%}</td><td>{r["illicit_thb_per_attempt"]:,.0f}</td><td>{r["check_cost_thb_per_case"]:,.0f}</td></tr>')
        b.append("</table></div>")
        if "default_rate" in table[0]:
            b.append("<div class=wide><table><tr><th>เจ้าหน้าที่</th><th>สินเชื่อที่เป็นหนี้เสีย</th><th>คนสุจริตที่เป็นหนี้เสีย</th><th>เงินที่สูญต่อเงินปล่อยกู้</th><th>กำไรต่อใบสมัคร (บาท)</th><th>กันคนที่จะเป็นหนี้เสีย</th><th>ปฏิเสธคนที่จะจ่ายครบ</th><th>เดือนที่ผ่าน KPI ครบ</th><th>คนสุจริตที่ได้กู้และผ่อนได้ดี</th><th>ยอดปล่อยกู้ต่อใบสมัคร (บาท)</th></tr>")
            for r in table:
                b.append(f'<tr><td>{officer(r)}</td><td>{r["default_rate"]:.1%} ({r["default_rate_min"]:.1%}–{r["default_rate_max"]:.1%})</td><td>{r["default_rate_honest"]:.1%}</td><td>{r["credit_loss_rate"]:.1%}</td>'
                         f'<td>{r["profit_thb_per_case"]:,.0f}</td><td>{r["bad_payers_refused_rate"]:.1%}</td><td>{r["good_payers_refused_rate"]:.1%}</td><td>{format(r["kpi_all_met_rate"], ".0%") if "kpi_all_met_rate" in r else "–"}</td><td>{format(r["good_customers_served_rate"], ".1%") if "good_customers_served_rate" in r else "–"}</td><td>{format(r["lent_thb_per_case"], ",.0f") if "lent_thb_per_case" in r else "–"}</td></tr>')
            b.append("</table></div>")
        lines = []
        for r in table[-2:]:
            exams = [x["exam"] for x in r.get("runs", []) if x["exam"]]
            if exams and len(exams[0]) > 1:
                lines.append(([(e[0]["cases"], sum(q["exam_fraud_blocked_rate"] for q in e) / len(e)) for e in zip(*exams)], 2 - len(lines), officer(r)))
        if lines:
            b.append(f'<h2>พัฒนาการเฉลี่ยของ {table[0]["seeds"]} ชุดสุ่ม</h2><p class="dim">ใบทุจริตที่กันได้ในข้อสอบชุดเดิม ที่ความเข้มเท่ากัน · แกนนอน: จำนวนใบสมัครสะสม</p>' + exam_chart(lines))
    b.append('<h2>ตัวเลขตามช่วง</h2><div class=wide><table><tr><th>ใบสมัครสะสม</th><th>ทุจริตผ่าน</th><th>สุจริตถูกสงสัยผิด</th></tr>')
    for p in pts[::max(1, len(pts) // 15)]:
        b.append(f'<tr><td>{p["cases"]:,}</td><td>{p["win"]:.1%}</td><td>{p["wrong"]:.1%}</td></tr>')
    b.append("</table></div>")
    data = json.dumps([[p["cases"], round(p["win"], 4), round(p["wrong"], 4)] for p in pts])
    out = os.path.join(state, "report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(PAGE.replace("DATA", data).replace("BODY", "".join(b)))
    return out
