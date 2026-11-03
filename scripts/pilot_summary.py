"""Aggregate pilot measures for pilot/REPORT.md (PILOT.md "Measures and go / no-go criteria").

Prints only what the go/no-go table needs: assessable share (overall and per keyword stratum),
NOT_ASSESSABLE reason codes, test levels, the J7 type of the outcome the main rule used, the S8
assessable share and reasons, and the Level A vs Level B cross-check count.
The split of assessable trials into POSITIVE / NEGATIVE / HARMFUL / CONFLICTING is written to
<out_json> only, not printed: the 10 hand-check trials (step 7) must be categorized by people who
have not seen the pipeline output, and even aggregate counts can give that away.

Usage: python3 scripts/pilot_summary.py <raw_dir> <final_dir> <results_dir> <pilot_sample_csv> <out_json>
"""
import collections
import csv
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rule  # noqa: E402

ASSESSABLE = {"POSITIVE", "NEGATIVE", "HARMFUL", "CONFLICTING"}


def main():
    raw_dir, final_dir, results_dir, sample_csv, out = map(pathlib.Path, sys.argv[1:6])
    with open(sample_csv, newline="") as f:
        stratum = {r["nct_id"]: r["keyword_stratum"] for r in csv.DictReader(f)}
    cats, reasons, strict_cats, strict_reasons = (collections.Counter() for _ in range(4))
    s8_cats, s8_reasons, levels, chosen_type, chosen_pos = (collections.Counter() for _ in range(5))
    by_stratum = collections.defaultdict(collections.Counter)
    cross_n = cross_same = 0
    rounds = 0
    for rf in sorted(results_dir.glob("NCT*.json")):
        res = json.loads(rf.read_text())
        nct = res["nct_id"]
        judgment = json.loads((final_dir / rf.name).read_text())
        record = json.loads((raw_dir / rf.name).read_text())
        rounds += bool(judgment.get("rounds"))
        cat = res["category"]
        cats[cat] += 1
        by_stratum[stratum[nct]]["assessable" if cat in ASSESSABLE else cat] += 1
        if cat not in ASSESSABLE:
            reasons[res.get("reason") or cat] += 1
        sf = res.get("strict_first") or {}
        strict_cats[sf.get("category")] += 1
        if sf.get("category") not in ASSESSABLE:
            strict_reasons[sf.get("reason") or sf.get("category")] += 1
        eff = res.get("efficacy_only") or {}
        s8_cats[eff.get("category")] += 1
        if eff.get("category") not in ASSESSABLE:
            s8_reasons[eff.get("reason") or eff.get("category")] += 1
        judged = {o["outcome_index"]: o for o in judgment.get("outcomes", [])}
        chosen = next((o for o in res.get("per_outcome", []) if o["outcome_index"] == res.get("outcome_index")), None)
        if chosen and cat in ASSESSABLE:
            lv = sorted({c["level"] for c in chosen.get("comparisons", []) if c.get("significant") is not None})
            levels["+".join(lv)] += 1
            chosen_type[(judged[res["outcome_index"]].get("j7") or {}).get("outcome_type")] += 1
            prim = rule.primary_indices(record)
            chosen_pos["first primary" if res["outcome_index"] == prim[0] else "a later primary"] += 1
        for o in res.get("per_outcome", []):  # Level B engine vs the sponsors' own posted analyses
            oj = judged.get(o["outcome_index"])
            if not oj:
                continue
            om = rule.outcome(record, o["outcome_index"])
            for c in o.get("comparisons", []):
                if c["level"] != "A" or len(c["groups"]) != 1 or c.get("significant") is None:
                    continue
                p_b, _ = rule.level_b(om, c["groups"][0], c.get("controls"), o.get("class_index"), oj.get("j4") or {})
                if p_b is not None:
                    cross_n += 1
                    cross_same += (p_b < o["threshold"]) == c["significant"]
    n = sum(cats.values())
    n_ass = sum(cats[c] for c in ASSESSABLE)
    report = {
        "trials": n, "assessable": n_ass, "categories": cats, "not_assessable_reasons": reasons,
        "assessable_by_keyword_stratum": {k: dict(v) for k, v in sorted(by_stratum.items())},
        "levels_used_assessable": levels, "j7_of_main_rule_outcome": chosen_type,
        "main_rule_outcome_position": chosen_pos, "rounds_used": rounds,
        "strict_first": {"categories": strict_cats, "not_assessable_reasons": strict_reasons},
        "s8": {"categories": s8_cats, "not_assessable_reasons": s8_reasons},
        "level_a_vs_b_cross_check": {"n": cross_n, "same_call": cross_same},
    }
    out.write_text(json.dumps(report, indent=1) + "\n")
    print(f"trials {n}; assessable {n_ass} ({n_ass / n:.0%}); NI/equivalence {cats.get('NI_OR_EQUIVALENCE', 0)}")
    print("  not assessable, by reason:", dict(reasons))
    for k, v in sorted(by_stratum.items()):
        print(f"  keyword {k}: {dict(v)}")
    print("  test level of the assessable comparisons:", dict(levels))
    print("  J7 type of the main-rule outcome (assessable trials):", dict(chosen_type))
    print("  main-rule outcome position:", dict(chosen_pos), "; trials with a round 2:", rounds)
    s_ass = sum(strict_cats[c] for c in ASSESSABLE)
    print(f"strict first-listed (S4): assessable {s_ass}; not assessable by reason {dict(strict_reasons)}")
    e_ass = sum(s8_cats[c] for c in ASSESSABLE)
    print(f"efficacy only (S8): assessable {e_ass}; not assessable by reason {dict(s8_reasons)}")
    print(f"Level A vs Level B cross-check: {cross_same}/{cross_n} same significance call")


if __name__ == "__main__":
    main()
