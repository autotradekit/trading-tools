"""The output shown in each README must be the output of the script."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Outputs(unittest.TestCase):
    def test_readme_shows_the_real_output(self):
        for tool in ("random-backtest", "profit-factor-luck"):
            with self.subTest(tool):
                out = subprocess.run([sys.executable, ROOT / tool / f"{tool}.py"], capture_output=True, text=True, check=True).stdout
                self.assertIn(out.strip(), (ROOT / tool / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
