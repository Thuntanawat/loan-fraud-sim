"""เพิ่มรายละเอียดการปลอมให้ชุดที่รันไปแล้ว: python3 describe_run.py runs/<run_id>

เขียน truth/falsifications.jsonl และ falsification_report.md ไม่แตะไฟล์เดิม
"""
import json
import os
import sys
from collections import Counter, defaultdict

from loansim.falsification import GAPS, ITEMS, METHODS, describe_falsification


def describe_all(data, cfg):
    added, verifs = defaultdict(list), defaultdict(list)
    for d in data["documents_added"]:
        added[d["application_id"]] += d["documents"]
    for v in data["verifications"]:
        verifs[v["application_id"]].append(v)
    truths = {t["application_id"]: t for t in data["ground_truth"]}
    outcomes = {o["application_id"]: o for o in data["outcomes"]}
    rows = []
    for app in data["applications"]:
        i = app["application_id"]
        if truths[i]["is_fraud"]:
            rows.append({"application_id": i, "case_id": truths[i]["case_id"], "final_outcome": outcomes[i]["final_outcome"],
                         "items": describe_falsification(app, truths[i], verifs[i], cfg, added[i])})
    return rows


def report(rows):
    total, passed, gaps, tests = Counter(), Counter(), defaultdict(Counter), defaultdict(Counter)
    for r in rows:
        for it in r["items"]:
            k = (it["is_document"], it["item"], it["method"])
            total[k] += 1
            for check in it["detection"]:
                tests[k][check] += 1
            if r["final_outcome"] == "approve":
                passed[k] += 1
                gaps[k][it["gap"]] += 1
    out = ["# อะไรปลอม ปลอมแบบไหน และทำไมถึงผ่าน", "",
           "ข้อมูลสังเคราะห์ 1 ใบมีได้หลายรายการ. \"ทำไมถึงผ่าน\" นับเฉพาะใบที่อนุมัติ", ""]
    for is_doc, title in ((True, "## เอกสาร"), (False, "## กลโกงที่ไม่ต้องใช้เอกสารปลอม")):
        out += [title, "", "| สิ่งที่เท็จ | เท็จแบบไหน | พบ (ใบ) | ผ่านอนุมัติ | ตรวจพบได้ด้วย | ทำไมถึงผ่าน |", "|---|---|---:|---:|---|---|"]
        for k in sorted((k for k in total if k[0] is is_doc), key=lambda k: -passed[k]):
            why = ", ".join(f"{GAPS[g]} {n}" for g, n in gaps[k].most_common()) or "-"
            out.append(f"| {ITEMS[k[1]]} | {METHODS[k[2]]} | {total[k]} | {passed[k]} ({passed[k] / total[k]:.0%}) | "
                       f"{', '.join(tests[k]) or 'ไม่มีการตรวจโดยตรง'} | {why} |")
        out.append("")
    empty = sum(not r["items"] for r in rows)
    if empty:
        out += [f"มี {empty} ใบที่แผนระบุว่าปลอมเอกสาร แต่ไม่มีเอกสารใดเปลี่ยนจริง จึงไม่มีรายละเอียด", ""]
    return "\n".join(out)


def write(rows, folder):
    with open(os.path.join(folder, "truth", "falsifications.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    with open(os.path.join(folder, "falsification_report.md"), "w", encoding="utf-8") as f:
        f.write(report(rows))


def main(folder):
    def load(path):
        with open(os.path.join(folder, path + ".jsonl"), encoding="utf-8") as f:
            return [json.loads(line) for line in f]
    with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
        cfg = json.load(f)["config"]
    data = {n: load("officer/" + n) for n in ("applications", "documents_added", "verifications")}
    data.update({n: load("truth/" + n) for n in ("ground_truth", "outcomes")})
    write(describe_all(data, cfg), folder)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
