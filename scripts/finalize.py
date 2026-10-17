"""Build final judgments: agent A where A and B agree, the adjudicator where they disagree.
Round-k files (<NCT>.r<k>.json) add their outcomes to the trial's final judgment.

Usage: python3 scripts/finalize.py <dir_A> <dir_ADJ> <agreement_json> <final_dir>
"""
import json
import pathlib
import sys


def main():
    dir_a, dir_adj, agreement, final = map(pathlib.Path, sys.argv[1:5])
    disagreements = json.loads(agreement.read_text())["disagreements"]
    final.mkdir(parents=True, exist_ok=True)
    for f in sorted(dir_a.glob("NCT*.json")):
        src = dir_adj / f.name if f.stem in disagreements else f
        judgment = json.loads(src.read_text())
        nct, _, round_tag = f.stem.partition(".")
        out = final / f"{nct}.json"
        if round_tag:
            base = json.loads(out.read_text())
            have = {o["outcome_index"] for o in base["outcomes"]}
            base["outcomes"] += [o for o in judgment["outcomes"] if o["outcome_index"] not in have]
            base.setdefault("rounds", []).append({"round": round_tag, "agent": judgment["agent"]})
            judgment = base
        out.write_text(json.dumps(judgment, indent=1) + "\n")
    print(f"final judgments: {len(list(final.glob('NCT*.json')))}")


if __name__ == "__main__":
    main()
