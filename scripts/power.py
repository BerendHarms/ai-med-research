"""Minimum detectable difference (H2) and Wilson CI half-widths (H1). Stdlib only.

H2: two-sided two-proportion z-test, alpha 0.05, power 0.80, equal n per group,
normal approximation without continuity correction. A Monte Carlo check runs at the end.

Usage: python3 scripts/power.py
"""
import math
import random
from statistics import NormalDist

Z = NormalDist()
ALPHA, POWER = 0.05, 0.80


def power_two_prop(p1, p2, n):
    pbar = (p1 + p2) / 2
    se0 = math.sqrt(2 * pbar * (1 - pbar) / n)
    se1 = math.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / n)
    z_a = Z.inv_cdf(1 - ALPHA / 2)
    return Z.cdf((abs(p2 - p1) - z_a * se0) / se1)


def mdd(p1, n):
    """Smallest increase d with power >= POWER for p1 vs p1 + d (bisection)."""
    lo, hi = 1e-6, 1 - p1 - 1e-6
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if power_two_prop(p1, p1 + mid, n) >= POWER else (mid, hi)
    return hi


def wilson_halfwidth(p, n):
    z = Z.inv_cdf(0.975)
    denom = 1 + z * z / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom


def simulated_power(p1, p2, n, sims=20000, seed=1):
    rng = random.Random(seed)
    z_a = Z.inv_cdf(1 - ALPHA / 2)
    hits = 0
    for _ in range(sims):
        x1 = sum(rng.random() < p1 for _ in range(n))
        x2 = sum(rng.random() < p2 for _ in range(n))
        pooled = (x1 + x2) / (2 * n)
        se = math.sqrt(2 * pooled * (1 - pooled) / n)
        if se > 0 and abs(x2 - x1) / n / se > z_a:
            hits += 1
    return hits / sims


def main():
    ns = [100, 200, 300, 400, 600]
    print("H2 minimum detectable difference (percentage points), alpha 0.05 two-sided, power 0.80")
    print("| comparator rate | " + " | ".join(f"n={n}/group" for n in ns) + " |")
    print("|---|" + "---|" * len(ns))
    for p1 in [0.10, 0.20, 0.30, 0.40]:
        print(f"| {p1:.0%} | " + " | ".join(f"+{mdd(p1, n) * 100:.1f}" for n in ns) + " |")
    print()
    print("H1 Wilson 95% CI half-width (percentage points)")
    print("| observed rate | " + " | ".join(f"n={n}" for n in ns) + " |")
    print("|---|" + "---|" * len(ns))
    for p in [0.10, 0.20, 0.30, 0.40]:
        print(f"| {p:.0%} | " + " | ".join(f"±{wilson_halfwidth(p, n) * 100:.1f}" for n in ns) + " |")
    print()
    p1, n = 0.20, 300
    d = mdd(p1, n)
    print(f"Monte Carlo check: p1={p1}, p2={p1 + d:.3f}, n={n}: "
          f"analytic power {power_two_prop(p1, p1 + d, n):.3f}, simulated {simulated_power(p1, p1 + d, n):.3f}")


if __name__ == "__main__":
    main()
