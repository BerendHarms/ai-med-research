"""Unit tests for scripts/analysis.py against published reference values."""
import math
import pathlib
import random
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import analysis  # noqa: E402


class CITest(unittest.TestCase):
    def test_wilson_reference(self):
        # Newcombe (1998a), example 81/263: 0.2553 to 0.3662
        lo, hi = analysis.wilson(81, 263)
        self.assertAlmostEqual(lo, 0.2553, places=4)
        self.assertAlmostEqual(hi, 0.3662, places=4)

    def test_newcombe_reference(self):
        # Newcombe (1998b), method 10, example 56/70 vs 48/80: +0.0524 to +0.3339
        lo, hi = analysis.newcombe(56, 70, 48, 80)
        self.assertAlmostEqual(lo, 0.0524, places=4)
        self.assertAlmostEqual(hi, 0.3339, places=4)

    def test_h2_verdicts(self):
        self.assertEqual(analysis.h2(30, 60, 10, 60)["verdict"], "hidden cures")
        self.assertEqual(analysis.h2(10, 60, 30, 60)["verdict"], "euphemism")
        self.assertEqual(analysis.h2(10, 60, 11, 60)["verdict"], "no evidence of a difference")


class LogisticTest(unittest.TestCase):
    def test_recovers_coefficients(self):
        rng = random.Random(1)
        rows = []
        for _ in range(4000):
            x1, x2 = rng.random(), float(rng.random() < 0.5)
            p = 1 / (1 + math.exp(-(-1.0 + 2.0 * x1 - 0.7 * x2)))
            rows.append((1.0 if rng.random() < p else 0.0, [x1, x2]))
        fit = analysis.logistic(rows, ["x1", "x2"])
        self.assertAlmostEqual(fit["intercept"]["coef"], -1.0, delta=0.2)
        self.assertAlmostEqual(fit["x1"]["coef"], 2.0, delta=0.25)
        self.assertAlmostEqual(fit["x2"]["coef"], -0.7, delta=0.15)


class LevelATest(unittest.TestCase):
    def test_level_a_only(self):
        res = {"category": "POSITIVE", "outcome_index": 0, "per_outcome": [{"outcome_index": 0, "comparisons": [
            {"level": "A", "significant": False, "direction": 1},
            {"level": "B", "significant": True, "direction": 1}]}]}
        self.assertEqual(analysis.level_a_only(res), "NEGATIVE")
        res["per_outcome"][0]["comparisons"] = [{"level": "B", "significant": True, "direction": 1}]
        self.assertEqual(analysis.level_a_only(res), "NOT_ASSESSABLE")


if __name__ == "__main__":
    unittest.main()
