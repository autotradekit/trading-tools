"""Run with: python3 -m unittest discover tests"""
import unittest
from collections import defaultdict
from pathlib import Path

from test_read_mt5_report import tool

ROOT = Path(__file__).resolve().parent.parent / "mt5-test-reports"
README = (ROOT / "README.md").read_text(encoding="utf-8")


class TestReports(unittest.TestCase):
    def test_readme_numbers_come_from_the_deals(self):
        for name, positions, trades in (("C", 8, 9), ("D", 116, 232)):
            fields, deals = tool.read(ROOT / f"{name}.html")
            deals = [d for d in deals if d["Type"] in ("buy", "sell")]
            results = [tool.result(d) for d in deals]
            self.assertAlmostEqual(sum(results), tool.number(fields["Total Net Profit"]), 2)
            fall, percent = tool.drawdown(results, tool.number(fields["Initial Deposit"]))
            self.assertEqual(fields["Balance Drawdown Maximal"], f"{fall:,.2f} ({percent:.2f}%)".replace(",", " "))
            self.assertIn(fields["Balance Drawdown Maximal"], README)
            self.assertIn(fields["Total Net Profit"], README)
            for column in ("Commission", "Swap"):
                self.assertIn(f"{sum(tool.number(d[column]) for d in deals):.2f}", README)
            self.assertEqual(fields["Total Trades"], str(trades))
            self.assertEqual(sum(d["Direction"] == "in" for d in deals), positions)
            self.assertIn(f"{positions} / {trades}", README)

    def test_every_position_of_d_is_closed_in_two_parts(self):
        _, deals = tool.read(ROOT / "D.html")
        exits, position = defaultdict(int), 0
        for d in deals:
            position += d["Direction"] == "in"
            exits[position] += d["Direction"] == "out"
        exits.pop(0, None)
        self.assertEqual(set(exits.values()), {2})


if __name__ == "__main__":
    unittest.main()
