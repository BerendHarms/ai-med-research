"""Assemble the main-run judgments and run the rule (pipeline steps after the agents).

  assemble <sample_csv> <out_dir>
      out_dir/ gets one judgment per sampled trial:
        - agent-judged trials: main/judgments/final/<NCT>.json (finalize.py output, all rounds merged);
        - sampled pilot trials: pilot/judgments/final/<NCT>.json (same prompts and pipeline, v1.4 q);
        - trials with no outcome to judge (v1.4 s): an empty judgment (schema 1.3, outcomes []),
          which rule.py evaluates from the script screen alone.
Usage: python3 scripts/main_post.py assemble main/sample_full.csv main/judgments/all
"""
import csv
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def cmd_assemble(sample_csv, out_dir):
    out = pathlib.Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    with open(sample_csv, newline="") as f:
        sample = list(csv.DictReader(f))
    no_outcome = {line.strip() for line in open(ROOT / "main" / "ids_no_outcomes.txt") if line.strip()}
    counts = {"agent": 0, "pilot": 0, "screen_only": 0, "missing": []}
    for r in sample:
        nct = r["nct_id"]
        main_final = ROOT / "main" / "judgments" / "final" / f"{nct}.json"
        pilot_final = ROOT / "pilot" / "judgments" / "final" / f"{nct}.json"
        if r["in_pilot"] == "1":
            shutil.copy(pilot_final, out / f"{nct}.json")
            counts["pilot"] += 1
        elif main_final.exists():
            shutil.copy(main_final, out / f"{nct}.json")
            counts["agent"] += 1
        elif nct in no_outcome:
            (out / f"{nct}.json").write_text(json.dumps(
                {"nct_id": nct, "schema_version": "1.3", "agent": "SCRIPT_SCREEN", "model": "none",
                 "outcomes": [], "notes": "no outcome to judge (v1.4 s)"}) + "\n")
            counts["screen_only"] += 1
        else:
            counts["missing"].append(nct)
    print(json.dumps(counts))
    if counts["missing"]:
        sys.exit("missing judgments for sampled trials")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    {"assemble": cmd_assemble}[cmd](*args)


if __name__ == "__main__":
    main()
