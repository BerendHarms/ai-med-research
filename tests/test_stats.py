"""Unit tests for scripts/stats.py. Each check uses a route that is independent of the code under test."""
import math
import pathlib
import random
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import stats  # noqa: E402


def fisher_float_reference(a, b, c, d):
    """Independent route: hypergeometric pmf in log space with floats and a tolerance."""
    r1, r2, c1 = a + b, c + d, a + c
    n = r1 + r2
    lc = lambda n_, k: math.lgamma(n_ + 1) - math.lgamma(k + 1) - math.lgamma(n_ - k + 1)
    pmf = lambda x: math.exp(lc(r1, x) + lc(r2, c1 - x) - lc(n, c1))
    p_obs = pmf(a)
    xs = range(max(0, c1 - r2), min(r1, c1) + 1)
    return sum(pmf(x) for x in xs if pmf(x) <= p_obs * (1 + 1e-9))


def t_density(x, df):
    ln_c = math.lgamma((df + 1) / 2) - math.lgamma(df / 2) - 0.5 * math.log(df * math.pi)
    return math.exp(ln_c - (df + 1) / 2 * math.log1p(x * x / df))


def t_two_sided_by_integration(t, df, steps=20000):
    """Independent route: Simpson integration of the density from 0 to |t|."""
    h = abs(t) / steps
    s = t_density(0, df) + t_density(abs(t), df)
    for i in range(1, steps):
        s += (4 if i % 2 else 2) * t_density(i * h, df)
    return 1 - 2 * s * h / 3


class TestParseP(unittest.TestCase):
    def test_forms(self):
        cases = {
            "0.003": (0.003, "eq"), "< 0.001": (0.001, "lt"), "<0.01": (0.01, "lt"),
            "<.001": (0.001, "lt"), "<=0.05": (0.05, "le"), "≤0.05": (0.05, "le"),
            ">0.05": (0.05, "gt"), ">= 0.1": (0.1, "ge"), "p=0.04": (0.04, "eq"),
            ".2616": (0.2616, "eq"), "0,003": (0.003, "eq"), "1.2E-5": (1.2e-5, "eq"),
            "NS": (None, "ns"), "n.s.": (None, "ns"), "not significant": (None, "ns"),
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                got = stats.parse_p(text)
                self.assertEqual(got[1], expected[1])
                if expected[0] is not None:
                    self.assertAlmostEqual(got[0], expected[0])

    def test_unparseable(self):
        for text in [None, "", "see comment", "1.5", "0.05 (adjusted)"]:
            with self.subTest(text=text):
                self.assertIsNone(stats.parse_p(text))

    def test_significance(self):
        sig = stats.p_is_significant
        self.assertTrue(sig((0.049, "eq"), 0.05))
        self.assertFalse(sig((0.05, "eq"), 0.05))           # exact p must be strictly below
        self.assertTrue(sig((0.05, "lt"), 0.05))            # bound at the threshold counts
        self.assertFalse(sig((0.05, "lt"), 0.025))          # Bonferroni m=2
        self.assertFalse(sig((0.001, "gt"), 0.05))
        self.assertFalse(sig((None, "ns"), 0.05))
        self.assertTrue(sig((0.02, "eq"), 0.05, one_sided=True))    # 0.04 two-sided
        self.assertFalse(sig((0.03, "eq"), 0.05, one_sided=True))   # 0.06 two-sided
        self.assertFalse(sig((0.6, "eq"), 0.05, one_sided=True))    # capped at 1


class TestFisher(unittest.TestCase):
    def test_hand_computed(self):
        # Margins 4/4/4: probabilities 1,16,36,16,1 over 70; observed 3 -> (1+16+16+1)/70.
        self.assertAlmostEqual(stats.fisher_exact_two_sided(3, 1, 1, 3), 34 / 70, places=12)
        # Margins 1/1/1: both tables have probability 1/2 -> p = 1.
        self.assertAlmostEqual(stats.fisher_exact_two_sided(1, 0, 0, 1), 1.0, places=12)

    def test_against_float_reference(self):
        rng = random.Random(42)
        for _ in range(300):
            cells = [rng.randint(0, 40) for _ in range(4)]
            if sum(cells) == 0:
                continue
            with self.subTest(cells=cells):
                self.assertAlmostEqual(stats.fisher_exact_two_sided(*cells),
                                       min(1.0, fisher_float_reference(*cells)), places=9)

    def test_symmetry(self):
        self.assertAlmostEqual(stats.fisher_exact_two_sided(2, 9, 11, 3),
                               stats.fisher_exact_two_sided(11, 3, 2, 9), places=12)


class TestStudentT(unittest.TestCase):
    def test_closed_forms(self):
        for t in [0.1, 0.7, 1.0, 2.5, 12.706, 40.0]:
            with self.subTest(t=t):
                # df=1 is the Cauchy distribution; df=2 also has a closed form.
                self.assertAlmostEqual(stats.t_two_sided_p(t, 1), 1 - 2 / math.pi * math.atan(t), places=10)
                self.assertAlmostEqual(stats.t_two_sided_p(t, 2), 1 - t / math.sqrt(t * t + 2), places=10)

    def test_against_integration(self):
        for t, df in [(2.0, 10), (2.228, 10), (1.5, 3.7), (3.1, 25), (0.4, 60), (2.6, 7.3)]:
            with self.subTest(t=t, df=df):
                self.assertAlmostEqual(stats.t_two_sided_p(t, df), t_two_sided_by_integration(t, df), places=7)

    def test_large_df_is_normal(self):
        self.assertAlmostEqual(stats.t_two_sided_p(1.959964, 1e7), 0.05, places=5)

    def test_zero(self):
        self.assertAlmostEqual(stats.t_two_sided_p(0.0, 12), 1.0, places=12)


class TestSummaryTests(unittest.TestCase):
    def test_welch_equal_case_df(self):
        t, df, p = stats.welch_t_test(5.0, 2.0, 30, 4.0, 2.0, 30)
        self.assertAlmostEqual(df, 58.0, places=9)                      # 2n - 2
        self.assertAlmostEqual(t, 1.0 / math.sqrt(8 / 30), places=12)
        self.assertAlmostEqual(p, stats.t_two_sided_p(t, 58.0), places=12)

    def test_welch_needs_two_per_group(self):
        with self.assertRaises(ValueError):
            stats.welch_t_test(1, 1, 1, 0, 1, 10)

    def test_z(self):
        z, p = stats.z_test_from_se(1.96, 1.0, 0.0, 0.0)
        self.assertAlmostEqual(p, 0.05, places=4)

    def test_se_from_ci(self):
        self.assertAlmostEqual(stats.se_from_ci95(-1.96, 1.96), 1.0, places=12)


if __name__ == "__main__":
    unittest.main()
