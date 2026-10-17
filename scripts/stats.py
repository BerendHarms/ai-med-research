"""Statistics for the positive-signal rule (PREREGISTRATION.md section 7). Stdlib only."""
import math
import re
from fractions import Fraction
from statistics import NormalDist

_Z = NormalDist()

# ---------------------------------------------------------------- p-value parsing

_NUM = r"(\d*\.?\d+(?:[eE][-+]?\d+)?)"
_P_PATTERNS = [
    (re.compile(r"^(?:p)?(<=|=<|≤)" + _NUM + r"$"), "le"),
    (re.compile(r"^(?:p)?<" + _NUM + r"$"), "lt"),
    (re.compile(r"^(?:p)?(>=|=>|≥)" + _NUM + r"$"), "ge"),
    (re.compile(r"^(?:p)?>" + _NUM + r"$"), "gt"),
    (re.compile(r"^(?:p=)?" + _NUM + r"$"), "eq"),
]
_NS = re.compile(r"^(ns|n\.s\.?|notsignificant|nonsignificant)$")


def parse_p(text):
    """Parse a posted pValue string. Returns (value, kind) or None.

    kind: 'eq' exact, 'lt'/'le' upper bound, 'gt'/'ge' lower bound, 'ns' not significant.
    """
    if text is None:
        return None
    s = str(text).strip().lower().replace(" ", "")
    s = re.sub(r"(\d),(\d)", r"\1.\2", s)  # decimal comma
    if not s:
        return None
    if _NS.match(s):
        return (None, "ns")
    for pattern, kind in _P_PATTERNS:
        m = pattern.match(s)
        if m:
            value = float(m.groups()[-1])
            if not 0 <= value <= 1:
                return None
            return (value, kind)
    return None


def p_is_significant(parsed, threshold, one_sided=False):
    """Section 7.1 rules. `parsed` comes from parse_p. Returns True/False."""
    value, kind = parsed
    if kind in ("gt", "ge", "ns"):
        return False
    if one_sided:
        value = min(1.0, 2 * value)
    if kind in ("lt", "le"):
        return value <= threshold
    return value < threshold


# ---------------------------------------------------------------- Fisher exact

def fisher_exact_two_sided(a, b, c, d):
    """Two-sided Fisher exact p for [[a, b], [c, d]], exact rational arithmetic.

    Sums the probabilities of all tables with the same margins that are no more likely
    than the observed table.
    """
    if min(a, b, c, d) < 0:
        raise ValueError("negative cell")
    r1, r2, c1 = a + b, c + d, a + c
    n = r1 + r2
    lo, hi = max(0, c1 - r2), min(r1, c1)
    weight = lambda x: math.comb(r1, x) * math.comb(r2, c1 - x)
    observed = weight(a)
    total = sum(weight(x) for x in range(lo, hi + 1) if weight(x) <= observed)
    return float(Fraction(total, math.comb(n, c1)))


# ---------------------------------------------------------------- Student t

def _betacf(a, b, x, max_iter=500, eps=3e-16, tiny=1e-300):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            return h
    raise RuntimeError("incomplete beta did not converge")


def betainc_reg(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    front = math.exp(ln_front)
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t, df):
    """Two-sided p-value of Student's t with df degrees of freedom."""
    if df <= 0:
        raise ValueError("df must be positive")
    return betainc_reg(df / 2.0, 0.5, df / (df + t * t))


def z_two_sided_p(z):
    return 2.0 * (1.0 - _Z.cdf(abs(z)))


# ---------------------------------------------------------------- tests on summary data

def welch_t_test(mean1, sd1, n1, mean2, sd2, n2):
    """Welch t-test from summary statistics. Returns (t, df, p)."""
    if n1 < 2 or n2 < 2:
        raise ValueError("Welch t-test needs n >= 2 per group")
    v1, v2 = sd1 * sd1 / n1, sd2 * sd2 / n2
    se = math.sqrt(v1 + v2)
    if se == 0:
        raise ValueError("zero standard error")
    t = (mean1 - mean2) / se
    df = (v1 + v2) ** 2 / (v1 * v1 / (n1 - 1) + v2 * v2 / (n2 - 1))
    return t, df, t_two_sided_p(t, df)


def z_test_from_se(est1, se1, est2, se2):
    """z-test on the difference of two independent estimates. Returns (z, p)."""
    se = math.sqrt(se1 * se1 + se2 * se2)
    if se == 0:
        raise ValueError("zero standard error")
    z = (est1 - est2) / se
    return z, z_two_sided_p(z)


def se_from_ci95(lower, upper):
    return (upper - lower) / 3.92
