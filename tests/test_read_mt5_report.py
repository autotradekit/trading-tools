"""Run with: python3 -m unittest discover tests"""
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "read-mt5-report"
SCRIPT = ROOT / "read-mt5-report.py"
spec = importlib.util.spec_from_file_location("read_mt5_report", SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def deal(direction, volume, profit):
    return {"Time": "2025.01.02 00:00:00", "Symbol": "X", "Type": "buy", "Direction": direction,
            "Volume": volume, "Commission": "0", "Swap": "", "Profit": profit}


class ReadMt5Report(unittest.TestCase):
    def test_deals_add_up_to_each_sample_report(self):
        for name in ("A", "B0", "B"):
            fields, deals = tool.read(ROOT / "samples" / f"{name}.html")
            results = [tool.result(d) for d in deals if d["Type"] in ("buy", "sell")]
            self.assertAlmostEqual(sum(results), tool.number(fields["Total Net Profit"]), 2)
            fall, percent = tool.drawdown(results, tool.number(fields["Initial Deposit"]))
            self.assertAlmostEqual(fall, tool.number(fields["Balance Drawdown Maximal"]), 2)
            self.assertIn(f"({percent:.2f}%)", fields["Balance Drawdown Maximal"])

    def test_partial_close_is_one_trade_and_a_reversal_is_not_paired(self):
        trips, overlap = tool.round_trips([deal("in", "0.3", "0"), deal("out", "0.1", "5"), deal("out", "0.2", "-1")])
        self.assertEqual([result for _, result, _ in trips], [4.0])
        self.assertTrue(overlap)
        self.assertEqual(tool.round_trips([deal("in", "0.1", "0"), deal("in/out", "0.2", "3")]), ([], False))

    def test_readme_shows_the_real_output(self):
        out = subprocess.run([sys.executable, SCRIPT, ROOT / "samples" / "B.html"], capture_output=True, text=True, check=True).stdout
        self.assertIn(out.strip(), (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
