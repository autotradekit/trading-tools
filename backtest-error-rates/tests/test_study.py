import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.stats import t

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from calibrate import maxima
from compare import outcomes
from experiment import decide
from independent import score, trial


class Study(unittest.TestCase):
    def test_null_tail(self):
        draws = maxima(np.random.default_rng(42), 4096)
        self.assertAlmostEqual((draws > 3.07097).mean(), 0.05, delta=0.015)

    def test_score_and_labels(self):
        x = np.random.default_rng(21).normal(size=(5, 312, 100))
        x[:, :, -1] += 2
        np.testing.assert_allclose(
            score(x), x.mean(1) * np.sqrt(312) / x.std(1, ddof=1)
        )
        self.assertEqual(trial(x, 1, 3)[1, "sim", "hit"], 5)
        self.assertEqual(trial(x, 0, 3)[0, "sim", "false"], 5)
        self.assertEqual(trial(x, 1, 1000)[1, "sim", "reject"], 5)
        yes = np.array([True, False, True])
        masks = outcomes(yes, np.array([False, True, True]))
        np.testing.assert_array_equal(np.sum(masks, axis=0), np.ones(3))

    def test_odd_blocks(self):
        x = np.random.default_rng(23).normal(size=(64, 100, 117))
        joint, _ = next(decide(x, [(0, 0)]))

        def winner(y):
            return (y.mean(2) / y.std(2, ddof=1)).argmax(1)

        rows = np.arange(64)
        first = x[rows, winner(x[:, :, :58]), 58:]
        second = x[rows, winner(x[:, :, 29:87]), 87:]
        for i, y in [(1, first), (2, np.column_stack([first[:, :29], second]))]:
            yes = y.mean(1) * np.sqrt(59) / y.std(1, ddof=1) > t.ppf(0.95, 58)
            self.assertEqual(joint[1, i, i], yes.sum())
