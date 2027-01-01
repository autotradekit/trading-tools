import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from attribution import panel, summarize


class Attribution(unittest.TestCase):
    def test_matched_shocks(self):
        x = np.random.default_rng(14).normal(size=(64, 100, 312))
        for k in (0, 1, 100):
            result = panel(x, k)
            train, p, pc, d, dc, fixed, active = result
            np.testing.assert_allclose(p - pc, d - dc)
            np.testing.assert_array_equal(active, p > d)
            stats = {(n, m): v for n, m, v, _, _ in summarize(result)}
            for case in ("stable", "lost"):
                self.assertAlmostEqual(sum(v for (n, m), v in stats.items()
                                           if m == "share" and n.startswith(case)), 1)
            self.assertEqual(stats["decay", "hit"], 0)
