"""รันชุดใบสมัครและบันทึกผล: python3 run_batch.py --n 1000 --fraud-rate 0.3 --seed 7"""
import argparse
import json
import os
from collections import Counter, defaultdict

import describe_run
from loansim import BaselineOfficer, load_config, run_batch

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {"applications": "officer", "documents_added": "officer", "verifications": "officer", "decisions": "officer",
         "repayments": "officer",
         "ground_truth": "truth", "outcomes": "truth"}


def summarize(data):
    apps = {a["application_id"]: a for a in data["applications"]}
    results = Counter(o["result"] for o in data["outcomes"])
    by_fraud, by_col = defaultdict(Counter), defaultdict(Counter)
    for o in data["outcomes"]:
        by_col[apps[o["application_id"]]["collateral"]["type"]][o["result"]] += 1
        for t in o["fraud_types"]:
            by_fraud[t][o["result"]] += 1
    good_lost = [o for o in data["outcomes"] if o["result"] == "good_rejected"]
    extra = {}
    if data["repayments"]:
        done = [o for o in data["outcomes"] if o["final_outcome"] == "approve"]
        extra["repayment"] = {
            "approved": len(done), "strategic_default": sum(o["defaulted"] and o["default_type"] == "strategic" for o in done),
            "hardship_default": sum(o["defaulted"] and o["default_type"] == "hardship" for o in done),
            "honest_default": sum(o["defaulted"] and not o["is_fraud"] for o in done),
            "credit_loss_thb": sum(o["credit_loss_thb"] for o in done), "profit_thb": sum(o["profit_thb"] for o in done)}
    return {
        **extra, "applications": len(apps), "results": dict(results),
        "good_rejected_but_eligible": sum(o["eligible_on_truth"] for o in good_lost),
        "used_request_info": sum(o["rounds"] > 1 for o in data["outcomes"]),
        "loss_exposure_thb": sum(o["loss_exposure_thb"] for o in data["outcomes"]),
        "verification_cost_thb": sum(o["verification_cost_thb"] for o in data["outcomes"]),
        "by_fraud_type": {k: dict(v) for k, v in sorted(by_fraud.items())},
        "by_collateral": {k: dict(v) for k, v in sorted(by_col.items())},
        "reject_codes": dict(Counter(c for o in data["outcomes"] if o["final_outcome"] == "reject"
                                     for c in o["decisive_codes"]).most_common()),
    }


def repay_lines(s):
    if "repayment" not in s:
        return []
    r = s["repayment"]
    return ["## หลังอนุมัติ", "", "| ผล | ใบ |", "|---|---:|", f"| อนุมัติทั้งหมด | {r['approved']} |",
            f"| ตั้งใจทิ้งหนี้ | {r['strategic_default']} |", f"| ผ่อนไม่ไหว | {r['hardship_default']} |",
            f"| (ในหนี้เสียทั้งหมด เป็นคนสุจริต) | {r['honest_default']} |", "",
            f"- ขาดทุนจากหนี้เสียหลังยึดหลักประกัน: {r['credit_loss_thb']:,} บาท",
            f"- กำไรสุทธิก่อนต้นทุนเงินทุน: {r['profit_thb']:,} บาท", ""]


def report(s, args):
    r = s["results"]
    fraud = r.get("fraud_approved", 0) + r.get("fraud_blocked", 0)
    good = r.get("good_approved", 0) + r.get("good_rejected", 0)
    lines = [f"# ผลรันชุดทดลอง (seed {args.seed})", "",
             "ข้อมูลสังเคราะห์ ตัวเลขขึ้นกับค่าเดาใน config.yaml ไม่ใช่อัตราทุจริตจริง", "",
             "| | ใบสมัคร | อนุมัติ | ไม่อนุมัติ |", "|---|---:|---:|---:|",
             f"| สุจริต | {good} | {r.get('good_approved', 0)} | {r.get('good_rejected', 0)} |",
             f"| ทุจริต | {fraud} | {r.get('fraud_approved', 0)} | {r.get('fraud_blocked', 0)} |", "",
             f"- คนสุจริตที่ถูกปฏิเสธทั้งที่ข้อเท็จจริงผ่านเกณฑ์: {s['good_rejected_but_eligible']}",
             f"- ใบที่ถูกขอข้อมูลเพิ่ม: {s['used_request_info']}",
             f"- วงเงินที่อนุมัติให้ใบทุจริต: {s['loss_exposure_thb']:,} บาท",
             f"- ค่าตรวจสอบรวม: {s['verification_cost_thb']:,} บาท", "",
             *repay_lines(s), "## ตามรูปแบบทุจริต (1 ใบมีได้หลายรูปแบบ)", "", "| รูปแบบ | ใบ | หลุดผ่าน | สัดส่วน |", "|---|---:|---:|---:|"]
    for k, v in sorted(s["by_fraud_type"].items(), key=lambda kv: -kv[1].get("fraud_approved", 0) / sum(kv[1].values())):
        n, ok = sum(v.values()), v.get("fraud_approved", 0)
        lines.append(f"| {k} | {n} | {ok} | {ok / n:.0%} |")
    lines += ["", "## ตามหลักประกัน", "", "| ประเภท | สุจริตอนุมัติ | สุจริตไม่อนุมัติ | ทุจริตหลุด | ทุจริตถูกกัน |", "|---|---:|---:|---:|---:|"]
    for k, v in s["by_collateral"].items():
        lines.append(f"| {k} | {v.get('good_approved', 0)} | {v.get('good_rejected', 0)} | {v.get('fraud_approved', 0)} | {v.get('fraud_blocked', 0)} |")
    lines += ["", "## เหตุผลที่ไม่อนุมัติ", "", "| รหัส | ใบ |", "|---|---:|", *(f"| {k} | {v} |" for k, v in s["reject_codes"].items())]
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=1000, help="จำนวนลูกค้า (แผน double_pledge 1 รายได้หลายใบ)")
    p.add_argument("--fraud-rate", type=float, default=0.3)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--config")
    p.add_argument("--profile", help="เช่น v2 (กลโกงแบบข้ามใบสมัคร)")
    p.add_argument("--out", help="โฟลเดอร์ผลลัพธ์ (ค่าเริ่มต้น runs/<profile>-seed<seed>-n<n>)")
    args = p.parse_args()
    cfg = load_config(args.config, args.profile)
    data = run_batch(args.n, args.fraud_rate, BaselineOfficer, cfg, args.seed)
    out = args.out or os.path.join(HERE, "runs", f"{args.profile or 'v1'}-seed{args.seed}-n{args.n}")
    for name, side in FILES.items():
        if name == "repayments" and "repayment" not in cfg:
            continue
        os.makedirs(os.path.join(out, side), exist_ok=True)
        with open(os.path.join(out, side, name + ".jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in data[name])
    describe_run.write(describe_run.describe_all(data, cfg), out)
    summary = summarize(data)
    with open(os.path.join(out, "run.json"), "w", encoding="utf-8") as f:
        json.dump({"schema_version": cfg["schema_version"], "seed": args.seed, "n": args.n, "fraud_rate": args.fraud_rate, "profile": args.profile,
                   "officer": BaselineOfficer.name, "summary": summary, "config": cfg}, f, ensure_ascii=False, indent=1)
    text = report(summary, args)
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
