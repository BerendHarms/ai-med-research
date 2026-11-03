"""Draw the pilot hand-check subset: 10 of the 30 pilot trials, seed 20261021 (pilot/PILOT.md).

The frame is pilot/pilot_sample.csv in its posted row order. Reads trial IDs only.
Deterministic: same CSV + same seed -> same subset.

Usage: python3 scripts/sample_handcheck.py   -> writes pilot/handcheck_ids.txt
"""
import csv
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED = 20261021
K = 10


def draw(ids, seed=SEED, k=K):
    return random.Random(seed).sample(ids, k)


def main():
    with open(ROOT / "pilot" / "pilot_sample.csv", newline="") as f:
        ids = [row["nct_id"] for row in csv.DictReader(f)]
    assert len(ids) == 30 and len(set(ids)) == 30
    picked = draw(ids)
    (ROOT / "pilot" / "handcheck_ids.txt").write_text("\n".join(picked) + "\n")
    print(f"hand-check subset (seed {SEED}, draw order):")
    for nct in picked:
        print(" ", nct)


if __name__ == "__main__":
    main()
