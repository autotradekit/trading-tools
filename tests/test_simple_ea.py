"""The results in the README of simple-ea must come from the two reports, and the deals must add up to them."""
import importlib
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SimpleEa(unittest.TestCase):
    def test_readme_shows_the_reports(self):
        sys.path.insert(0, str(ROOT / "read-mt5-report"))
        tool = importlib.import_module("read-mt5-report")
        fields = []
        for year in (2024, 2025):
            report, deals = tool.read(ROOT / "simple-ea/reports" / f"SimpleCrossEA-{year}.html")
            total = sum(tool.result(d) for d in deals if d["Type"] in ("buy", "sell"))
            self.assertAlmostEqual(total, tool.number(report["Total Net Profit"]), 2)
            percent = [re.search(r"\((.*)\)", report[name])[1] for name in ("Profit Trades (% of total)", "Equity Drawdown Maximal")]
            fields.append([f"{total:,.2f}", report["Profit Factor"], report["Total Trades"], *percent])
        readme = (ROOT / "simple-ea/README.md").read_text(encoding="utf-8")
        for name, *cells in zip(("Net profit", "Profit factor", "Trades", "Winning trades", "Equity drawdown"), *fields):
            self.assertIn(f"| {name} | {' | '.join(cells)} |", readme)


if __name__ == "__main__":
    unittest.main()
