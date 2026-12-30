"""วิเคราะห์ 3 แกน: ทุจริตที่ผ่าน ทุจริตที่ถูกกันไว้ และสุจริตที่ถูกสงสัย

    python3 analyze.py --out results/<ชื่อ> <knowledge.db> [<knowledge.db> ...]
แต่ละไฟล์คือ 1 ชุดสุ่ม ช่วง low-high ในตารางคือค่าต่ำสุด-สูงสุดระหว่างชุด ฐานข้อมูลที่สุ่มเก็บจะถ่วงน้ำหนักให้เอง
ได้ axes.json (ยอดสรุป), ตาราง CSV และ report.md
"""
import argparse
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from data import DETECT, load

BANDS = {"วงเงินที่ขอ": ("amount", [0, 20000, 50000, 100000, 200000, 500000, 1e9]), "อายุ": ("age", [0, 30, 40, 50, 60, 99]),
         "อายุงาน (เดือน)": ("months_in_job", [0, 12, 24, 48, 96, 1e4]), "รายได้ที่แจ้ง": ("income", [0, 12000, 20000, 30000, 50000, 1e9]),
         "LTV": ("ltv", [0, .2, .4, .5, .6, .7, 99]), "DSR": ("dsr", [0, .2, .3, .4, .5, .6, 99]),
         "คะแนนแก้ไขเอกสาร": ("tamper", [0, .3, .4, .5, .6, 1])}
PLAIN = {"หลักประกัน": "collateral_type", "อาชีพ": "occupation", "สาขา": "branch_id", "ช่องทาง": "channel"}


def rate(x, y):
    """สัดส่วนถ่วงน้ำหนัก พร้อมค่าต่ำสุด-สูงสุดระหว่างชุดสุ่ม"""
    if not len(x):
        return {"n": 0, "rate": None, "low": None, "high": None}
    by = [np.average(g[y], weights=g.w) for _, g in x.groupby("run")]
    return {"n": len(x), "rate": float(np.average(x[y], weights=x.w)), "low": float(min(by)), "high": float(max(by))}


def share(x, mask):
    return float(x.w[mask].sum() / x.w.sum()) if len(x) else None


def table(rows, path):
    t = pd.DataFrame(rows)
    t.to_csv(path, index=False, float_format="%.4f")
    return t


def repayment(d, f, h, out):
    """หนี้เสีย: ใครเป็น และการปฏิเสธเพราะเสี่ยงไม่จ่ายถูกคนแค่ไหน (would_default บอกได้แม้ใบที่ไม่ได้ปล่อยกู้)"""
    d = d.assign(bad=d.would_default.fillna(0).astype(bool))
    f, h = d.loc[f.index], d.loc[h.index]
    honest = d[d.is_fraud == 0]
    groups = {"สุจริต": honest, "ทุจริตทั้งหมด": f, "ทุจริต: มิจฉาชีพ": f[f.who == "professional"], "ทุจริต: คนเดือดร้อน": f[f.who == "in_need"],
              "ทุจริต: ตั้งใจเบี้ยวอย่างเดียว": f[f.types.map(lambda t: set(t) == {"strategic_default"})],
              "ทุจริต: ตั้งใจเบี้ยวร่วมกับวิธีอื่น": f[f.types.map(lambda t: "strategic_default" in t and len(t) > 1)],
              "ทุจริต: ไม่ได้ตั้งใจเบี้ยว": f[f.types.map(lambda t: "strategic_default" not in t)]}
    rows, allok = [], d[d.ok]
    for n, x in groups.items():
        ok, no = x[x.ok], x[x.unable]
        b = rate(ok, "bad")
        rows.append({"group": n, "applications": len(x), "approved": rate(x, "ok")["rate"], "loans": len(ok), "bad_debt": b["rate"], "low": b["low"], "high": b["high"],
                     "share_of_loans": ok.w.sum() / allok.w.sum(), "share_of_credit_loss": (ok.credit_loss_thb * ok.w).sum() / (allok.credit_loss_thb * allok.w).sum(),
                     "refused_as_unable": rate(x, "unable")["rate"], "refused_rightly": rate(no, "bad")["rate"]})
    table(rows, out / "repayment.csv")
    rows = []
    for name, col in PLAIN.items():
        for v, x in h.groupby(col):
            rows.append({"dimension": name, "value": v, "n": len(x), "refused_as_unable": rate(x, "unable")["rate"], "bad_debt": rate(x[x.ok], "bad")["rate"]})
    for name, (col, edges) in BANDS.items():
        for v, x in h.groupby(pd.cut(h[col], edges), observed=True):
            rows.append({"dimension": name, "value": str(v), "n": len(x), "refused_as_unable": rate(x, "unable")["rate"], "bad_debt": rate(x[x.ok], "bad")["rate"]})
    table(rows, out / "repayment_dimensions.csv")
    no = h[h.unable]
    return {"bad_debt": rate(allok, "bad"), "credit_loss_per_lent": float((allok.credit_loss_thb * allok.w).sum() / (allok.lent * allok.w).sum()),
            "eligible_honest_refused_as_unable": rate(h, "unable"), "of_those_would_have_repaid": 1 - rate(no, "bad")["rate"] if len(no) else None,
            "fraud_refused_as_unable": rate(f, "unable")}


def analyse(d, out):
    f, h = d[d.is_fraud == 1], d[d.honest_ok]
    a, b, fa, ok = f[f.ok], f[~f.ok & ~f.declined], h[h.false_alarm], h[h.ok]
    s = {"runs": int(d.run.nunique()), "cases": len(d),
         "fraud_approved": rate(f, "ok"), "false_alarm": rate(h, "false_alarm"), "noise_reject": rate(h, "noise_reject"),
         "fraud_cases": len(f), "eligible_honest": len(h), "n_approved_fraud": len(a), "n_blocked_fraud": len(b), "n_false_alarm": len(fa),
         "harmless_share_of_approved": share(a, a.harmless), "loss_thb": float((a.loss * a.w).sum()),
         "loss_thb_not_harmless": float((a.loss * a.w)[~a.harmless].sum()),
         "blocked_by_suspicion": share(b, b.suspected), "blocked_by_credit_rules_only": share(b, b.policy & ~b.suspected),
         "false_alarm_with_failed_check": share(fa, fa.failed_checks > 0)}

    # ---- แกน 1 และ 2: วิธีทุจริต
    types = [c[2:] for c in d if c.startswith("t_")]
    rows, gates = [], []
    for t in types:
        x = f[f["t_" + t].notna()]
        solo = x[x.types.map(len) == 1]
        checks, codes = DETECT.get(t, ([], []))
        blocked = x[~x.ok]
        rows.append({"type": t, **rate(x, "ok"), "rate_without": rate(f[f["t_" + t].isna()], "ok")["rate"],
                     "n_alone": len(solo), "rate_alone": rate(solo, "ok")["rate"], "harmless_of_approved": share(x[x.ok], x[x.ok].harmless),
                     "blocked_for_right_reason": share(blocked, blocked.codes.map(lambda c: bool(c & set(codes))))})
        for check in [c for c in checks if "c_" + c in d]:      # ถึงด่านที่ควรจับได้แล้วเกิดอะไรขึ้น ไม่นับใบที่ตกเกณฑ์สินเชื่อไปก่อน
            y = x[~x.policy]
            state = y["c_" + check].fillna("not_run")
            for k in ("not_run", "pass", "inconclusive", "fail"):
                gates.append({"type": t, "check": check, "state": k, "share_of_type": share(y, state == k), **rate(y[state == k], "ok"),
                              "share_of_approved": share(y[y.ok], state[y.ok] == k)})
    table(sorted(rows, key=lambda r: -(r["rate"] or 0)), out / "fraud_types.csv")
    table(gates, out / "gates.csv")

    k = f.types.map(len).clip(upper=6)
    table([{"lies": int(n), **rate(f[k == n], "ok")} for n in sorted(k.unique())], out / "number_of_lies.csv")
    combo = f.types.map("+".join)
    big = [c for c, n in combo.value_counts().items() if n >= 100]
    table(sorted(({"combination": c, **rate(f[combo == c], "ok")} for c in big), key=lambda r: -r["rate"]), out / "combinations.csv")
    tactics = sorted({t for x in f.tactics for t in x})
    if tactics:
        table([{"tactic": t, **rate(f[f.tactics.map(lambda x: t in x)], "ok"),
                "rate_without": rate(f[f.tactics.map(lambda x: t not in x)], "ok")["rate"]} for t in tactics], out / "tactics.csv")

    # แผนหลายสาขา: ใบไหนของแผนที่ผ่าน และค้นซ้ำรอบสองหรือยัง
    multi = f[f.types.map(lambda t: bool({"double_pledge", "loan_stacking"} & set(t)))].copy()
    if len(multi):
        multi["order"] = multi.groupby(["run", "case_id"]).seq.rank().clip(upper=4).astype(int)
        multi["searched_again"] = multi.dup_searches > 1
        m = multi[~multi.policy]
        table([{"by": c, "value": v, **rate(x, "ok")} for c in ("order", "searched_again") for v, x in m.groupby(c)], out / "multi_branch.csv")

    # ---- ทุกมิติของใบสมัคร สองแกนคู่กัน
    dims = dict(PLAIN)
    d2 = d.copy()
    for name, (col, edges) in BANDS.items():
        d2[name] = pd.cut(d2[col], edges).astype(str)
        dims[name] = name
    f2, h2, rows = d2[d2.is_fraud == 1], d2[d2.honest_ok], []
    for name, col in dims.items():
        values = [str(i) for i in pd.IntervalIndex.from_breaks(BANDS[name][1])] if name in BANDS else sorted(d2[col].dropna().unique())
        for v in values:
            p, q = rate(f2[f2[col] == v], "ok"), rate(h2[h2[col] == v], "false_alarm")
            if p["n"] + q["n"]:
                rows.append({"dimension": name, "value": v, **{"fraud_" + x: y for x, y in p.items()}, **{"honest_" + x: y for x, y in q.items()}})
    table(rows, out / "dimensions.csv")

    # ---- แกน 2 และ 3: สัญญาณแต่ละตัวโดนใครบ้าง (เฉพาะใบที่ผ่านเกณฑ์สินเชื่อปกติ)
    g = pd.concat([f[~f.policy], h[~h.policy]])
    seen = pd.Series([a | ({"เอกสาร: สัญญาณแก้ไข"} if t > .45 else set()) | ({"ราคาประเมินสูงกว่าราคากลาง 25%"} if p > 1.25 * r else set())
                      for a, t, p, r in zip(g.found, g.tamper, g.appraised_value, g.reference_value)], index=g.index)
    nf, nh = g.w[g.is_fraud == 1].sum(), g.w[g.is_fraud == 0].sum()
    rows = []
    for code in sorted({c for x in seen for c in x}):
        has = seen.map(lambda c: code in c)
        xf, xh = g[has & (g.is_fraud == 1)], g[has & (g.is_fraud == 0)]
        pf, ph = xf.w.sum() / nf, xh.w.sum() / nh
        rows.append({"signal": code, "n_fraud": len(xf), "n_honest": len(xh), "seen_in_fraud": pf, "seen_in_honest": ph,
                     "fraud_still_approved": rate(xf, "ok")["rate"], "honest_wrongly_refused": rate(xh, "false_alarm")["rate"],
                     "share_of_false_alarms": share(fa, seen.reindex(fa.index).map(lambda c: code in c)),
                     # โอกาสที่ใบซึ่งมีสัญญาณนี้ทุจริตจริง ถ้าในตลาดมีทุจริตแค่ 1% แทนสัดส่วนในสนามแข่ง
                     "true_if_1pct_fraud": .01 * pf / (.01 * pf + .99 * ph) if pf + ph else None})
    table(sorted(rows, key=lambda r: -(r["share_of_false_alarms"] or 0)), out / "signals.csv")
    s["fraud_share_of_cases"] = share(d, d.is_fraud == 1)

    # ความคุ้มของการลงพื้นที่กับวงเงิน
    if "t_nominee_borrower" in f:
        x = f[f.t_nominee_borrower.notna() & ~f.policy].copy()
        x["band"], x["visited"] = pd.cut(x.amount, BANDS["วงเงินที่ขอ"][1]).astype(str), x.c_field_visit.notna()
        order = [str(i) for i in pd.IntervalIndex.from_breaks(BANDS["วงเงินที่ขอ"][1])]
        table([{"amount": b, "visited": share(y, y.visited), **rate(y, "ok")} for b in order if len(y := x[x.band == b])], out / "nominee_by_amount.csv")

    if (d.w == 1).all():        # ต้องมีทุกใบจึงรู้ว่าใครเป็นลูกค้าเก่า
        back, again = h.person_order > 0, f[f.person_order > 0]
        clean = ~back & (h.failed_checks == 0)
        table([{"group": n, **rate(h[m], "false_alarm"), "share_of_false_alarms": share(fa, m.reindex(fa.index))}
               for n, m in (("ลูกค้าเก่า", back), ("ลูกค้าใหม่", ~back), ("ลูกค้าใหม่ ไม่มีผลตรวจเตือน", clean))], out / "returning.csv")
        s["repeat_at_same_branch"] = {"honest": int(h[back].same_branch_as_before.sum()), "honest_total": int(back.sum()),
                                      "fraud": int(again.same_branch_as_before.sum()), "fraud_total": len(again)}

    hits = {n: Counter() for n in ("blocked_fraud", "false_alarm")}
    for n, x in (("blocked_fraud", b[~b.policy]), ("false_alarm", fa)):
        for rs, w in zip(x.rules, x.w):
            hits[n].update({r: w for r in rs})
    rows = []
    for r, _ in (hits["blocked_fraud"] + hits["false_alarm"]).most_common():
        good, bad = hits["blocked_fraud"][r], hits["false_alarm"][r]
        rows.append({"rule": r, "blocked_fraud": good, "false_alarm": bad, "fraud_per_false_alarm": good / max(1, bad)})
    if rows:
        table(rows, out / "officer_rules.csv")

    if d.would_default.notna().any():
        s["repayment"] = repayment(d, f, h, out)

    # ---- ใบที่อนุมัติแล้ว: อะไรยังแยกทุจริตออกจากสุจริตได้
    rows = []
    for col in [c for c in d if c.startswith("c_")]:
        for v in ("not_run", "pass", "inconclusive", "fail"):
            pa, po = share(a, a[col].fillna("not_run") == v), share(ok, ok[col].fillna("not_run") == v)
            rows.append({"check": col[2:], "state": v, "approved_fraud": pa, "approved_honest": po, "lift": pa / po if po else None})
    table(rows, out / "approved_lookalikes.csv")
    return s


def from_metrics(dbs, start, out):
    """สิ่งที่เท็จในใบทุจริต (อะไร แบบไหน ผ่านเท่าไร) นับจาก metrics.jsonl ข้าง ๆ ฐานข้อมูล มีตั้งแต่รุ่น 6"""
    total = {}
    for i, db in enumerate(dbs):
        path = Path(db).with_name("metrics.jsonl")
        rows = [json.loads(x) for x in open(path, encoding="utf-8")] if path.exists() else []
        for r in rows[int(len(rows) * start):]:
            for k, v in r.get("falsified", {}).items():
                t = total.setdefault(k, {"n": 0, "approved": 0, "gaps": Counter(), "by": {}})
                t["n"], t["approved"] = t["n"] + v["n"], t["approved"] + v["approved"]
                t["gaps"].update(v["gaps"])
                b = t["by"].setdefault(i, [0, 0])
                b[0], b[1] = b[0] + v["n"], b[1] + v["approved"]
    if total:
        rows = []
        for k, t in sorted(total.items(), key=lambda x: -x[1]["approved"]):
            by, item = [a / n for n, a in t["by"].values()], k.split("|")
            rows.append({"item": item[0], "method": item[1], "n": t["n"], "approved": t["approved"], "rate": t["approved"] / t["n"], "low": min(by), "high": max(by),
                         **{"approved_" + g: t["gaps"][g] / max(1, t["approved"]) for g in ("found", "checked_but_missed", "not_checked", "no_direct_check")}})
        table(rows, out / "falsified.csv")


def md(t, pct):
    t = t.copy()
    for c in pct:
        t[c] = t[c].map(lambda v: "-" if pd.isna(v) else f"{v:.1%}")
    head = "| " + " | ".join(t.columns) + " |\n|" + "---|" * len(t.columns) + "\n"
    return head + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in t.itertuples(index=False)) + "\n"


def report(s, trend, out, start):
    p = lambda r: f"{r['rate']:.1%} ({r['low']:.1%}-{r['high']:.1%})"
    read = lambda n: pd.read_csv(out / n)
    t = [f"# ผลวิเคราะห์ 3 แกน\n\nข้อมูลสังเคราะห์ {s['runs']} ชุดสุ่ม {s['cases']:,} ใบ ตัดช่วงแรก {start:.0%} ที่ agent กำลังเรียนรู้ออก ในวงเล็บคือช่วงระหว่างชุดสุ่ม\n",
         f"- ทุจริตที่ผ่าน: {p(s['fraud_approved'])} ของใบทุจริต",
         f"- สุจริตที่ถูกสงสัย: {p(s['false_alarm'])} ของคนสุจริตที่ผ่านเกณฑ์",
         f"- สุจริตที่ตกเกณฑ์เพราะค่าที่วัดคลาดเคลื่อน (ไม่ได้ถูกสงสัย): {p(s['noise_reject'])}",
         f"- ในทุจริตที่ผ่าน {s['harmless_share_of_approved']:.1%} กู้ยอดเดิมได้อยู่แล้วถ้าพูดความจริง\n",
         "## แกน 1 และ 2: วิธีทุจริต\n", md(read("fraud_types.csv")[["type", "n", "rate", "low", "high", "rate_alone", "blocked_for_right_reason"]],
                                             ["rate", "low", "high", "rate_alone", "blocked_for_right_reason"]),
         "## ด่านที่ควรจับได้\n", md(read("gates.csv")[["type", "check", "state", "share_of_type", "rate", "share_of_approved"]], ["share_of_type", "rate", "share_of_approved"]),
         "## จำนวนเรื่องที่โกหกต่อใบ\n", md(read("number_of_lies.csv"), ["rate", "low", "high"]),
         "## แกน 3: สัญญาณที่ทำให้คนสุจริตโดนสงสัย\n", md(read("signals.csv").head(12), ["seen_in_fraud", "seen_in_honest", "fraud_still_approved", "honest_wrongly_refused", "share_of_false_alarms", "true_if_1pct_fraud"]),
         "## ตามลักษณะใบสมัคร\n", md(read("dimensions.csv")[["dimension", "value", "fraud_n", "fraud_rate", "honest_n", "honest_rate", "honest_low", "honest_high"]],
                                      ["fraud_rate", "honest_rate", "honest_low", "honest_high"]),
         "## ตามเวลา (แบ่ง 10 ช่วง รวมช่วงเรียนรู้)\n", md(trend, ["fraud_approved", "false_alarm", "noise_reject"])]
    (out / "report.md").write_text("\n".join(t), encoding="utf-8")


def read_one(job):
    i, path = job
    d = load(path)
    return d.assign(run=f"{i}:{Path(path).parent.name}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--start", type=float, default=.5, help="ตัดช่วงแรกทิ้งกี่ส่วน ใช้ 0 กับชุดที่เจ้าหน้าที่ไม่ได้เรียนรู้")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with Pool(min(4, len(a.db))) as pool:
        d = pd.concat(pool.map(read_one, enumerate(a.db)), ignore_index=True)
    trend = []
    for b, x in d.groupby((d.pos * 10).astype(int)):
        f, h = x[x.is_fraud == 1], x[x.honest_ok]
        trend.append({"block": b + 1, "fraud_approved": rate(f, "ok")["rate"], "false_alarm": rate(h, "false_alarm")["rate"],
                      "noise_reject": rate(h, "noise_reject")["rate"], "threshold": round(x.threshold.median(), 3) if x.threshold.notna().any() else None})
    trend = table(trend, a.out / "trend.csv")
    s = analyse(d[d.pos >= a.start].reset_index(drop=True), a.out)
    from_metrics(a.db, a.start, a.out)
    report(s, trend, a.out, a.start)
    (a.out / "axes.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1))
