import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import experiment as sim


class Experiment(unittest.TestCase):
    def test_intervals(self):
        self.assertEqual(sim.wilson(0, 0), ("", "", ""))
        self.assertAlmostEqual(sim.wilson(0, 10)[2], 0.2775328)
        self.assertAlmostEqual(sim.wilson(10, 10)[1], 0.7224672)
        p, l, h = sim.paired(0, 0, 64)
        self.assertEqual(p, 0)
        self.assertLess(l, 0)
        self.assertAlmostEqual(l, -h)

    def test_bartlett(self):
        x = np.arange(40.0).reshape(2, 20)
        # Quadratic form with a triangular kernel.
        j = np.arange(20)
        w = np.maximum(0, 1 - np.abs(j[:, None] - j) / 9)
        u = x - x.mean(1, keepdims=True)
        np.testing.assert_allclose(sim.nw(x) ** 2, np.diag(u @ w @ u.T) / 19)

    def test_models(self):
        for m in range(8):
            x = sim.noise(np.random.default_rng([12, m]), m, 8, 3, 5200)
            self.assertAlmostEqual(
                np.corrcoef(x[:, 0].ravel(), x[:, 1].ravel())[0, 1], 0.5, delta=0.05
            )
            phi = [0, -0.4, -0.1, 0.1, 0.4, 0, 0, 0][m]
            self.assertAlmostEqual(
                np.corrcoef(x[..., 1:].ravel(), x[..., :-1].ravel())[0, 1],
                phi,
                delta=0.04,
            )

    def test_decisions_and_labels(self):
        x = sim.noise(np.random.default_rng(18), 0, 8, 100, 312)
        for (a, k), (joint, _) in zip(
            [(0, 0), (10, 1), (1, 100)], sim.decide(x, [(0, 0), (10, 1), (1, 100)])
        ):
            counts = joint.diagonal(axis1=1, axis2=2)
            np.testing.assert_equal(counts.sum(0), 8)
            if k == 0:
                np.testing.assert_equal(counts[0], 0)
            if k == 100:
                np.testing.assert_equal(counts[1], 0)
            if a == 10:
                np.testing.assert_equal(counts[0], 8)

    def test_shift_in_last_block(self):
        x = sim.noise(np.random.default_rng(12), 0, 4, 100, 104)
        y = x.copy()
        y[:, :, 78:] += 50
        a, b = [next(sim.decide(panel, [(1, 1)]))[1] for panel in (x, y)]
        np.testing.assert_equal(a[:2], b[:2])
        self.assertTrue((b[2] > a[2]).all())
