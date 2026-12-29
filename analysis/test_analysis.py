"""python3 -m unittest test_analysis   (รันการแข่งขันสั้น ๆ แล้วเทียบยอดกับ metrics.jsonl ของ agent)"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("LOAN_SIM", HERE.parent))


class Counts(unittest.TestCase):
    def test_same_counts_as_the_agents_own_metrics(self):
        from data import load
        with tempfile.TemporaryDirectory() as tmp:
            run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, cwd=HERE, stdout=subprocess.DEVNULL)
            run("collect.py", "--out", f"{tmp}/r", "--root", ROOT, "--cases", 3000, "--arms", "duel", "--seeds", 5)
            state = Path(tmp) / "r/duel-s5"
            rows = [json.loads(x) for x in open(state / "metrics.jsonl")]
            d = load(state / "knowledge.db")
            d = d[d.seq <= rows[-1]["total_cases"]]
            total = lambda k: sum(r[k] for r in rows)
            self.assertEqual(((d.is_fraud == 1) & d.ok).sum(), total("fraud_approved"))
            self.assertEqual(d.honest_ok.sum(), total("honest_eligible"))
            self.assertEqual((d.false_alarm | d.noise_reject).sum(), total("false_reject"))
            if "false_alarm" in rows[0]:
                self.assertEqual(d.false_alarm.sum(), total("false_alarm"))
            run("analyze.py", "--out", f"{tmp}/out", state / "knowledge.db")
            self.assertTrue((Path(tmp) / "out/report.md").exists())


if __name__ == "__main__":
    unittest.main()
