"""Summarize a run: categories, reasons, test levels, and a Level A vs Level B cross-check.

The cross-check: where a trial posted its own analysis (Level A) for one experimental group,
we also compute our Level B test on the same groups and compare the significance calls.
This tests the Level B engine against the sponsors' own statistics.

Usage: python3 scripts/dryrun_report.py <raw_dir> <final_judgments_dir> <results_dir> <out_json>
"""
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rule  # noqa: E402


def main():
    raw_dir, jdir, rdir, out = map(pathlib.Path, sys.argv[1:5])
    cats, reasons, levels, strict = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    efficacy = collections.Counter()
    cross, rows = [], []
    for rf in sorted(rdir.glob("NCT*.json")):
        res = json.loads(rf.read_text())
        cats[res["category"]] += 1
        if res.get("reason"):
            reasons[res["reason"]] += 1
        if res.get("strict_first"):
            strict[res["strict_first"]["category"]] += 1
        eff = res.get("efficacy_only")
        efficacy[eff["category"] if eff else "not computed (schema 1.2)"] += 1
        chosen = next((o for o in res.get("per_outcome", []) if o["outcome_index"] == res.get("outcome_index")), None)
        lv = sorted({c["level"] for c in (chosen or {}).get("comparisons", []) if c.get("significant") is not None})
        levels["+".join(lv) or "-"] += 1
        rows.append({"nct_id": res["nct_id"], "category": res["category"], "reason": res.get("reason"),
                     "outcome_index": res.get("outcome_index"), "levels": lv})

        record = json.loads((raw_dir / rf.name).read_text())
        judgment = json.loads((jdir / rf.name).read_text())
        judged = {o["outcome_index"]: o for o in judgment.get("outcomes", [])}
        for o in res.get("per_outcome", []):
            oj = judged.get(o["outcome_index"])
            if not oj:
                continue
            om = rule.outcome(record, o["outcome_index"])
            control = (oj.get("j2") or {}).get("control_group_id")
            for c in o.get("comparisons", []):
                if c["level"] != "A" or len(c["groups"]) != 1 or c.get("significant") is None:
                    continue
                p_b, detail = rule.level_b(om, c["groups"][0], c.get("controls") or [control], o.get("class_index"),
                                           oj.get("j4") or {})
                if p_b is None:
                    continue
                cross.append({"nct_id": res["nct_id"], "outcome_index": o["outcome_index"],
                              "posted": c.get("p_raw") or c.get("ci"), "level_a_significant": c["significant"],
                              "level_b_p": p_b, "level_b_test": detail["test"],
                              "level_b_significant": p_b < o["threshold"]})
    agree = sum(x["level_a_significant"] == x["level_b_significant"] for x in cross)
    report = {"categories": cats, "reasons": reasons, "levels_used": levels, "strict_first": strict,
              "efficacy_only": efficacy,
              "cross_check": {"n": len(cross), "same_call": agree, "items": cross}, "trials": rows}
    out.write_text(json.dumps(report, indent=1) + "\n")
    print("categories:", dict(cats))
    print("NOT_ASSESSABLE reasons:", dict(reasons))
    print("levels used:", dict(levels))
    print("strict first-listed:", dict(strict))
    print("efficacy-only (S8):", dict(efficacy))
    print(f"Level A vs Level B cross-check: {agree}/{len(cross)} same significance call")
    for x in cross:
        if x["level_a_significant"] != x["level_b_significant"]:
            print("  differs:", x["nct_id"], x["outcome_index"], "posted", x["posted"],
                  f"{x['level_b_test']} p={x['level_b_p']:.4g}")


if __name__ == "__main__":
    main()
