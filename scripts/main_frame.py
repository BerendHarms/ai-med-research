"""Main-run frame and seeded samples (PREREGISTRATION.md v1.4 amendments p and q).

  frame  <out_csv>
      Snapshot trials with allocation RANDOMIZED, >= 2 registry arm groups and a non-empty whyStopped
      (metadata only). Columns: nct_id, keyword_stratum, why_stopped, phases, sponsor_class, enrollment.
  sample <frame_csv> <j1_final_json> <n> <pilot_ids> <out_csv>
      Primary group = final J1 BUSINESS_FUNDING; comparator = seeded sample (20261019) of final J1
      ENROLLMENT, the size of the primary group; then a seeded subsample (20261020) of size n per group
      if n is smaller. Frames are sorted by NCT id before sampling.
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
COMPARATOR_SEED = 20261019
BUDGET_SEED = 20261020


def load_snapshot():
    manifest = json.loads(MANIFEST.read_text())
    path = MANIFEST.parent / manifest["file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest["sha256"], "snapshot does not match manifest"
    return [json.loads(line) for line in path.read_text().splitlines()]


def in_frame(r):
    return r["allocation"] == "RANDOMIZED" and len(r["arm_types"]) >= 2 and (r["why_stopped"] or "").strip()


def cmd_frame(out_csv):
    rows = sorted((r for r in load_snapshot() if in_frame(r)), key=lambda r: r["nct_id"])
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["nct_id", "keyword_stratum", "why_stopped", "phases", "sponsor_class", "enrollment"])
        for r in rows:
            enrol = (r.get("enrollment") or {}).get("count") if isinstance(r.get("enrollment"), dict) else r.get("enrollment")
            w.writerow([r["nct_id"], stratum(r["why_stopped"]), r["why_stopped"], "|".join(r["phases"] or []),
                        (r.get("sponsor") or {}).get("class"), enrol])
    print(f"frame: {len(rows)} randomized trials with >= 2 arm groups and a stop reason")


def draw(ids, k, seed):
    ids = sorted(ids)
    return sorted(random.Random(seed).sample(ids, k)) if k < len(ids) else ids


def cmd_sample(frame_csv, j1_final, n, pilot_ids, out_csv):
    n = int(n)
    with open(frame_csv, newline="") as f:
        frame = {r["nct_id"]: r for r in csv.DictReader(f)}
    final = json.loads(pathlib.Path(j1_final).read_text())["final"]
    assert set(final) == set(frame), "J1 labels must cover the frame exactly"
    pilot = {line.strip() for line in open(pilot_ids) if line.strip()}
    primary = sorted(k for k, v in final.items() if v["category"] == "BUSINESS_FUNDING")
    enrol = sorted(k for k, v in final.items() if v["category"] == "ENROLLMENT")
    comparator = draw(enrol, len(primary), COMPARATOR_SEED)
    groups = {"PRIMARY": draw(primary, n, BUDGET_SEED), "COMPARATOR": draw(comparator, n, BUDGET_SEED)}
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["nct_id", "group", "j1_subtype", "in_pilot", "keyword_stratum", "phases", "sponsor_class",
                    "enrollment"])
        for name, ids in groups.items():
            for k in ids:
                r = frame[k]
                w.writerow([k, name, final[k]["subtype"] or "", int(k in pilot), r["keyword_stratum"], r["phases"],
                            r["sponsor_class"], r["enrollment"]])
    print(f"primary group {len(primary)}, enrollment {len(enrol)}, comparator sample {len(comparator)}; "
          f"subsample n = {n}: primary {len(groups['PRIMARY'])}, comparator {len(groups['COMPARATOR'])}; "
          f"pilot trials sampled: {sum(k in pilot for g in groups.values() for k in g)}")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    {"frame": cmd_frame, "sample": cmd_sample}[cmd](*args)


if __name__ == "__main__":
    main()
