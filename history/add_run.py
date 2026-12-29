"""เก็บผลของ run ที่หยุดแล้วเข้า history/ โดยไม่ทับของเดิม และเขียน checkpoint ไว้ให้รันต่อได้
python3 add_run.py <โฟลเดอร์ --state ของ duel> <ชื่อใหม่ เช่น agents-v5>
python3 add_run.py --restore <ชื่อ> <โฟลเดอร์ปลายทางใหม่>"""
import lzma, shutil, sqlite3, sys, tempfile
from pathlib import Path

H = Path(__file__).resolve().parent
KEEP = ("checkpoint.json", "metrics.jsonl", "status.json", "rules.json", "evaluation.json", "learned.json",
        "truth/falsifications.jsonl", "knowledge.db")


def pack(src, dst):
    with open(src, "rb") as a, lzma.open(dst, "wb", preset=6) as b:
        shutil.copyfileobj(a, b, 1 << 20)


def add(state, name, home=H):
    state, out = Path(state), Path(home) / name
    if not (state / "metrics.jsonl").exists():
        sys.exit(f"ไม่พบ metrics.jsonl ใน {state}")
    if (state / "status.json").exists() and '"running"' in (state / "status.json").read_text(encoding="utf-8"):
        sys.exit("run นี้ยังทำงานอยู่ สั่ง duel stop ก่อน")
    out.mkdir(parents=True)   # มีชื่อนี้แล้วจะหยุดทันที ไม่ทับผลเดิม
    for f in KEEP:
        if not (state / f).exists():
            continue
        (out / f).parent.mkdir(exist_ok=True)
        if f == "knowledge.db":
            with tempfile.TemporaryDirectory() as t:   # สำเนาที่รวม WAL แล้ว
                a, b = sqlite3.connect(state / f), sqlite3.connect(Path(t) / f)
                a.backup(b); a.close(); b.close()
                pack(Path(t) / f, out / (f + ".xz"))
        else:
            pack(state / f, out / (f + ".xz"))
    return out


def restore(name, dest, home=H):
    dest = Path(dest)
    dest.mkdir(parents=True)
    for f in sorted((Path(home) / name).rglob("*.xz")):
        to = (dest / f.relative_to(Path(home) / name)).with_suffix("")
        to.parent.mkdir(exist_ok=True)
        with lzma.open(f) as a, open(to, "wb") as b:
            shutil.copyfileobj(a, b, 1 << 20)
    return dest


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--restore":
        print(restore(sys.argv[2], sys.argv[3]))
    elif len(sys.argv) == 3:
        print(add(sys.argv[1], sys.argv[2]))
    else:
        sys.exit(__doc__)
