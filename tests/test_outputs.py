"""The output shown in each README must be the output of the script."""
import shutil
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

    def test_formulas_readme_shows_the_real_output(self):
        folder = ROOT / "calculator-formulas"
        node = shutil.which("node")
        version = subprocess.run([node, "--version"], capture_output=True, text=True, check=True).stdout if node else "v0.0"
        if tuple(map(int, version.strip("v \n").split(".")[:2])) < (22, 18):
            self.skipTest("needs Node.js 22.18 or newer")
        # Newer versions may print a warning about types to stderr, so only stdout is compared.
        out = subprocess.run([node, "example.ts"], cwd=folder, capture_output=True, text=True, check=True).stdout
        self.assertIn(out.strip(), (folder / "README.md").read_text(encoding="utf-8"))
        saved = subprocess.run([sys.executable, folder / "reference/calc_ref.py"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(saved, (folder / "reference/golden_vectors.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
