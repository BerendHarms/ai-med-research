"""Confirmatory analysis (PREREGISTRATION.md section 8, as amended in v1.4). Scripts do all statistics.

H1: POSITIVE share among assessable primary-group trials (Wilson 95% CI), and among all primary-group trials.
H2: POSITIVE share, primary minus comparator, among assessable trials: two-sided Fisher exact test and
    Newcombe hybrid-score 95% CI for the risk difference.
Secondary: logistic regression of POSITIVE on group, phase 3, industry sponsor, log enrollment (assessable trials).
Sensitivity: S1 industry only; S2 EXPLICIT_BUSINESS subtype only; S3 Level A comparisons only; S4 strict
first-listed primary outcome; S7 without the pilot trials; S8 efficacy outcomes only.
(S5 needs MIXED trials, which the budget subsample did not judge; S6 is the main analysis since v1.4 p.)

Usage: python3 scripts/analysis.py <sample_csv> <results_dir> <out_json>
"""
import collections
import csv
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stats  # noqa: E402

ASSESSABLE = ("POSITIVE", "NEGATIVE", "HARMFUL", "CONFLICTING")
Z = 1.959963984540054


def wilson(x, n, z=Z):
    if n == 0:
        return None, None
    p = x / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def newcombe(x1, n1, x2, n2):
    """Newcombe (1998) method 10 hybrid-score CI for p1 - p2."""
    p1, p2 = x1 / n1, x2 / n2
    l1, u1 = wilson(x1, n1)
    l2, u2 = wilson(x2, n2)
    d = p1 - p2
    return d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def h2(pos1, n1, pos2, n2):
    if not n1 or not n2:
        return {"n_primary": n1, "n_comparator": n2, "note": "a group has no assessable trials"}
    lo, hi = newcombe(pos1, n1, pos2, n2)
    p = stats.fisher_exact_two_sided(pos1, n1 - pos1, pos2, n2 - pos2)
    d = pos1 / n1 - pos2 / n2
    verdict = ("hidden cures" if d > 0 else "euphemism") if p < 0.05 else "no evidence of a difference"
    return {"primary": [pos1, n1], "comparator": [pos2, n2], "difference": d, "ci95": [lo, hi],
            "fisher_p": p, "verdict": verdict}


def solve(a, b):
    """Gauss-Jordan solve a x = b; returns (x, inverse of a)."""
    n = len(a)
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-12:
            raise ZeroDivisionError("singular matrix")
        m[c], m[piv] = m[piv], m[c]
        f = m[c][c]
        m[c] = [v / f for v in m[c]]
        for r in range(n):
            if r != c and m[r][c]:
                g = m[r][c]
                m[r] = [v - g * w for v, w in zip(m[r], m[c])]
    return [m[i][-1] for i in range(n)], [m[i][n:2 * n] for i in range(n)]


def logistic(rows, names):
    """IRLS logistic regression. rows: [(y, [x...])] with an intercept added. Returns coefficients and Wald CIs."""
    k = len(names) + 1
    beta = [0.0] * k
    for _ in range(100):
        grad, hess = [0.0] * k, [[0.0] * k for _ in range(k)]
        for y, x in rows:
            x = [1.0] + x
            eta = sum(b * v for b, v in zip(beta, x))
            p = 1 / (1 + math.exp(-max(-30, min(30, eta))))
            w = p * (1 - p)
            for i in range(k):
                grad[i] += (y - p) * x[i]
                for j in range(k):
                    hess[i][j] += w * x[i] * x[j]
        step, cov = solve(hess, grad)
        beta = [b + s for b, s in zip(beta, step)]
        if max(abs(s) for s in step) < 1e-8:
            break
    out = {}
    for i, name in enumerate(["intercept"] + names):
        se = math.sqrt(cov[i][i])
        out[name] = {"coef": beta[i], "se": se, "or": math.exp(beta[i]),
                     "or_ci95": [math.exp(beta[i] - Z * se), math.exp(beta[i] + Z * se)],
                     "p": stats.z_two_sided_p(beta[i] / se) if se > 0 else None}
    if any(abs(b) > 10 or v["se"] > 50 for b, v in zip(beta, out.values())):
        out["warning"] = "possible separation: estimates unstable"
    return out


def level_a_only(res):
    """S3: the main-rule category recomputed from Level A comparisons of the chosen outcome only."""
    if res["category"] not in ASSESSABLE:
        return res["category"]
    chosen = next(o for o in res["per_outcome"] if o["outcome_index"] == res["outcome_index"])
    usable = [c for c in chosen.get("comparisons", []) if c["level"] == "A" and c.get("significant") is not None]
    if not usable:
        return "NOT_ASSESSABLE"
    fav = any(c["significant"] and c["direction"] > 0 for c in usable)
    unf = any(c["significant"] and c["direction"] < 0 for c in usable)
    return "CONFLICTING" if fav and unf else "POSITIVE" if fav else "HARMFUL" if unf else "NEGATIVE"


def summarize(trials, key):
    """Counts and H1 for one variant (key: trial -> category)."""
    out = {}
    for g in ("PRIMARY", "COMPARATOR"):
        cats = collections.Counter(key(t) for t in trials if t["group"] == g)
        n_all = sum(cats.values())
        n_ass = sum(cats[c] for c in ASSESSABLE)
        pos = cats["POSITIVE"]
        out[g] = {"n": n_all, "assessable": n_ass, "positive": pos, "categories": dict(cats),
                  "positive_share_assessable": pos / n_ass if n_ass else None,
                  "wilson95": wilson(pos, n_ass) if n_ass else None,
                  "positive_share_all": pos / n_all if n_all else None}
    out["H2"] = h2(out["PRIMARY"]["positive"], out["PRIMARY"]["assessable"],
                   out["COMPARATOR"]["positive"], out["COMPARATOR"]["assessable"])
    return out


def main():
    sample_csv, results_dir, out = map(pathlib.Path, sys.argv[1:4])
    with open(sample_csv, newline="") as f:
        sample = list(csv.DictReader(f))
    trials = []
    for s in sample:
        res = json.loads((results_dir / f"{s['nct_id']}.json").read_text())
        trials.append({**s, "res": res})
    main_cat = lambda t: t["res"]["category"]
    report = {"main": summarize(trials, main_cat)}
    reasons = collections.defaultdict(collections.Counter)
    for t in trials:
        if main_cat(t) not in ASSESSABLE:
            reasons[t["group"]][t["res"].get("reason") or main_cat(t)] += 1
    report["not_assessable_reasons"] = {g: dict(c) for g, c in reasons.items()}

    # secondary: adjusted logistic regression among assessable trials
    rows = []
    for t in trials:
        if main_cat(t) not in ASSESSABLE:
            continue
        try:
            enrol = float(t["enrollment"] or 0)
        except ValueError:
            enrol = 0.0
        rows.append((1.0 if main_cat(t) == "POSITIVE" else 0.0,
                     [1.0 if t["group"] == "PRIMARY" else 0.0, 1.0 if "PHASE3" in t["phases"] else 0.0,
                      1.0 if t["sponsor_class"] == "INDUSTRY" else 0.0, math.log(enrol + 1)]))
    try:
        report["secondary_logistic"] = logistic(rows, ["group_primary", "phase3", "industry", "log_enrollment"])
    except (ZeroDivisionError, OverflowError, ValueError) as e:
        report["secondary_logistic"] = {"error": str(e)}

    variants = {
        "S1_industry_only": (lambda t: t["sponsor_class"] == "INDUSTRY", main_cat),
        "S2_explicit_business_only": (lambda t: t["group"] == "COMPARATOR" or t["j1_subtype"] == "EXPLICIT_BUSINESS",
                                      main_cat),
        "S3_level_a_only": (lambda t: True, lambda t: level_a_only(t["res"])),
        "S4_strict_first_listed": (lambda t: True, lambda t: (t["res"].get("strict_first") or {}).get("category")),
        "S7_without_pilot_trials": (lambda t: t["in_pilot"] == "0", main_cat),
        "S8_efficacy_only": (lambda t: True, lambda t: (t["res"].get("efficacy_only") or {}).get("category")),
    }
    report["sensitivity"] = {name: summarize([t for t in trials if keep(t)], key)
                             for name, (keep, key) in variants.items()}
    s8_reasons = collections.defaultdict(collections.Counter)
    for t in trials:
        e = t["res"].get("efficacy_only") or {}
        if e.get("category") not in ASSESSABLE:
            s8_reasons[t["group"]][e.get("reason") or e.get("category")] += 1
    report["s8_not_assessable_reasons"] = {g: dict(c) for g, c in s8_reasons.items()}
    report["ni_or_equivalence"] = sum(1 for t in trials if main_cat(t) == "NI_OR_EQUIVALENCE")
    out.write_text(json.dumps(report, indent=1) + "\n")

    def line(name, r):
        p, c, h = r["PRIMARY"], r["COMPARATOR"], r["H2"]
        fmt = lambda x: "n/a" if x is None else f"{x:.1%}"
        hs = (f"diff {h['difference']:+.1%} (95% CI {h['ci95'][0]:+.1%} to {h['ci95'][1]:+.1%}), "
              f"Fisher p = {h['fisher_p']:.3g} -> {h['verdict']}") if "difference" in h else h.get("note")
        print(f"{name:28s} primary {p['positive']}/{p['assessable']} ({fmt(p['positive_share_assessable'])}) "
              f"vs comparator {c['positive']}/{c['assessable']} ({fmt(c['positive_share_assessable'])}); {hs}")

    m = report["main"]
    lo, hi = m["PRIMARY"]["wilson95"] or (None, None)
    print(f"H1: {m['PRIMARY']['positive']}/{m['PRIMARY']['assessable']} assessable primary-group trials POSITIVE "
          f"({m['PRIMARY']['positive_share_assessable']:.1%}, Wilson 95% CI {lo:.1%}-{hi:.1%}); "
          f"{m['PRIMARY']['positive_share_all']:.1%} of all {m['PRIMARY']['n']} primary-group trials")
    line("H2 (main)", m)
    for name, r in report["sensitivity"].items():
        line(name, r)
    print("categories:", {g: m[g]["categories"] for g in ("PRIMARY", "COMPARATOR")})
    print("not assessable:", report["not_assessable_reasons"])
    lg = report["secondary_logistic"]
    if "group_primary" in lg:
        g = lg["group_primary"]
        print(f"adjusted OR (primary vs comparator) {g['or']:.2f} (95% CI {g['or_ci95'][0]:.2f}-{g['or_ci95'][1]:.2f}), "
              f"p = {g['p']:.3g}" + (f"  [{lg['warning']}]" if "warning" in lg else ""))
    else:
        print("logistic:", lg)


if __name__ == "__main__":
    main()
