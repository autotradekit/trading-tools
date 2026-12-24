"""histdata-clock on synthetic files. No real quotes are used."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "histdata-clock/histdata-clock.py"
spec = importlib.util.spec_from_file_location("histdata_clock", SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def ticks(*start, count=1440):
    """One quote a minute, every price pair is used once."""
    return [(tool.ms(datetime(*start)) + i * 60_000, 1_000_000 + i * 10, 1_000_020 + i * 10) for i in range(count)]


class HistdataClock(unittest.TestCase):
    def test_to_utc(self):
        # Sunday opening on the clock of the file, and 17:00 in New York as UTC
        for file, utc in (((2017, 1, 8, 17), 22), ((2017, 3, 19, 17), 21), ((2018, 10, 28, 17), 21), ((2018, 12, 2, 17), 22),
                          ((2025, 3, 9, 16), 21), ((2025, 3, 30, 17), 21), ((2025, 7, 6, 17), 21), ((2025, 10, 26, 16), 21),
                          ((2025, 11, 2, 17), 22)):
            self.assertEqual(tool.to_utc(datetime(*file)), datetime(*file[:3], utc))

    def test_openings(self):
        friday, sunday = ticks(2024, 7, 12, 16, count=60), ticks(2024, 7, 14, 17)
        self.assertEqual(tool.openings(friday + sunday), [datetime(2024, 7, 14, 17)])
        self.assertEqual(tool.openings(sunday), [datetime(2024, 7, 14, 17)])  # the file starts with the opening
        self.assertEqual(tool.openings(ticks(2024, 7, 10)), [])

    def test_repeated_hour(self):
        rows = ticks(2024, 7, 10)
        self.assertEqual(tool.repeats(rows), [])
        self.assertEqual(tool.repeats(rows[:120] + rows[60:]),
                         [(datetime(2024, 7, 10, 1, 59), datetime(2024, 7, 10, 1), 60)])

    def test_empty_hours(self):
        rows = ticks(2024, 7, 10)
        self.assertEqual(tool.empty_hours(rows), [])
        self.assertEqual(tool.empty_hours(rows[:120] + rows[300:]), [datetime(2024, 7, 10, h) for h in (2, 3, 4)])
        self.assertEqual(tool.empty_hours(ticks(2024, 7, 12, 16, count=60) + ticks(2024, 7, 14, 17)), [])

    def test_files(self):
        with tempfile.TemporaryDirectory() as folder:
            one, bad = Path(folder) / "h.zip", Path(folder) / "h.csv"
            with zipfile.ZipFile(one, "w") as archive:
                archive.writestr("DAT_ASCII_EURUSD_T_202407.csv", "20240710 000003660,1.306600,1.306770,0\n")
                archive.writestr("DAT_ASCII_EURUSD_T_202407.txt", "status")
            self.assertEqual(tool.read(one), [(tool.ms(datetime(2024, 7, 10)) + 3660, 1_306_600, 1_306_770)])
            for text in ("", "20240710 000060000,1.3,1.4,0\n", "20240710 0000,1.3,1.4,0\n", "20240710 256000000,1.3,1.4,0\n", "20240710 000003660,1.3\n", "20240710 000003660,1.3,1.4\n",
                         "20240710 000060;1.3;1.4;1.2;1.3;0\n", "20240710 000000;1.3;1.4;0\n", "20240710 000000000;1.3;1.4;1.2;1.3;0\n"):
                bad.write_text(text)
                with self.assertRaises(ValueError):
                    tool.read(bad)
            bars = Path(folder) / "m1.csv"
            bars.write_text("20240710 000100;1.306600;1.306770;1.306500;1.306600;0\n")
            self.assertEqual(tool.read(bars), [(tool.ms(datetime(2024, 7, 10, 0, 1)), 1_306_600, 1_306_770, 1_306_500, 1_306_600)])
            run = subprocess.run([sys.executable, SCRIPT, one], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("Hours without quotes inside trading weeks: 0", run.stdout)


if __name__ == "__main__":
    unittest.main()
