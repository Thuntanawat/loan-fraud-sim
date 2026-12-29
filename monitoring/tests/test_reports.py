import os, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import reports


class T(unittest.TestCase):
    def test_finds_hides_and_renders(self):
        with tempfile.TemporaryDirectory() as d:
            for f, t in {"agents/results/v4/report.html": "<p>x</p>", "agents/results/v10/report.html": "y", "agents/results/report.html": "copy",
                         "simulation/runs/a/report.md": "x", "simulation/runs/b/report.md": "# หัว <script>\n\n| รหัส | ใบ |\n|---|---:|\n| LTV_OVER_LIMIT | 5 |\n\n- **ก** `a<b` [ข](https://x.y/?a=1&b=2) [ค](file.md)\n  ต่อ\n"}.items():
                p = Path(d, f)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(t, encoding="utf-8")
            got = reports.find(d, ["simulation/runs/a/report.md"])
            self.assertEqual([r["id"] for r in got], ["r-agents-v10", "r-agents-v4", "r-agents", "r-simulation-runs-b"])
            h = reports.render(got[3])
            for want in ("<h1>หัว &lt;script&gt;</h1>", "วงเงินต่อมูลค่าหลักประกันเกินเกณฑ์", "<td class=num>5</td>", "<code>a&lt;b</code>",
                         'href="https://x.y/?a=1&amp;b=2"', " ค ต่อ</li>"):
                self.assertIn(want, h)
            reports.export(got, Path(d, "out"))
            self.assertEqual(sorted(os.listdir(Path(d, "out"))), ["index.json", "r-agents-v10.html", "r-agents-v4.html", "r-agents.html", "r-simulation-runs-b.html"])


if __name__ == "__main__":
    unittest.main()
