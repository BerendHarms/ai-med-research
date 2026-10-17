"""Draw the seeded pilot samples from the frozen snapshot (see pilot/PILOT.md).

1. Trial pilot: 20 trials from the pure BUSINESS_FUNDING keyword stratum + 10 from the pure
   ENROLLMENT stratum, among trials with >= 2 registry arm groups (single-arm trials are
   NOT_ASSESSABLE by script and never reach the agents).
2. Classifier pilot: 40 whyStopped strings from each of 5 keyword strata (200 total).

Reads registry metadata only. Deterministic: same snapshot + same seeds -> same output.
Usage: python3 scripts/sample_pilot.py
"""
import csv
import hashlib
import json
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from strata import stratum  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "snapshot" / "manifest-2026-10-17.json"
TRIAL_SEED = 20261017
CLASSIFIER_SEED = 20261018
TRIAL_QUOTA = [("BUSINESS_FUNDING", 20), ("ENROLLMENT", 10)]
CLASSIFIER_STRATA = ["BUSINESS_FUNDING", "ENROLLMENT", "MIXED", "DATA_MENTION", "OTHER"]
CLASSIFIER_PER_STRATUM = 40


def load_snapshot():
    manifest = json.loads(MANIFEST.read_text())
    path = MANIFEST.parent / manifest["file"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == manifest["sha256"], "snapshot file does not match its manifest"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows) == manifest["count"]
    return sorted(rows, key=lambda r: r["nct_id"])


def main():
    rows = load_snapshot()
    for r in rows:
        r["stratum"] = stratum(r["why_stopped"])

    rng = random.Random(TRIAL_SEED)
    trials = []
    for name, k in TRIAL_QUOTA:
        frame = [r for r in rows if r["stratum"] == name and len(r["arm_types"]) >= 2]
        trials += [(name, len(frame), r) for r in rng.sample(frame, k)]

    rng = random.Random(CLASSIFIER_SEED)
    strings = []
    for name in CLASSIFIER_STRATA:
        frame = [r for r in rows if r["stratum"] == name]
        strings += [(name, r) for r in rng.sample(frame, CLASSIFIER_PER_STRATUM)]

    out = ROOT / "pilot"
    out.mkdir(exist_ok=True)
    with open(out / "pilot_sample.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["nct_id", "keyword_stratum", "frame_size", "phases", "allocation",
                    "sponsor_class", "n_registry_arms", "why_stopped"])
        for name, frame_size, r in trials:
            w.writerow([r["nct_id"], name, frame_size, "|".join(r["phases"]), r["allocation"],
                        (r["sponsor"] or {}).get("class"), len(r["arm_types"]), r["why_stopped"]])
    with open(out / "classifier_sample.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["nct_id", "keyword_stratum", "why_stopped"])
        for name, r in strings:
            w.writerow([r["nct_id"], name, r["why_stopped"]])

    ids = [r["nct_id"] for _, _, r in trials]
    assert len(set(ids)) == len(ids)
    print("trial pilot:", len(ids), "trials; sha256 of ID list:",
          hashlib.sha256(",".join(ids).encode()).hexdigest()[:16])
    for name, frame_size, _ in trials[:1] + trials[20:21]:
        print(f"  frame {name}: {frame_size} eligible trials")
    print("classifier pilot:", len(strings), "strings")


if __name__ == "__main__":
    main()
