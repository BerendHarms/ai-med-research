"""Adjudication bookkeeping for trial judgments (pilot step 4).

  tasks <raw_dir> <extract_dir> <dir_A> <dir_B> <agreement_json> <out_json>
      The adjudication list: every file where A and B disagree on a label (agreement.py), plus every
      file where A's judgment fails verify.py (finalize.py copies A where they agree, so A's errors
      must be fixed by the adjudicator). Writes {"disagreements": {...}, "tasks": {...}}; finalize.py
      reads the "disagreements" keys, so pass this file to finalize.py instead of agreement.json.
  sides <dir_A> <dir_B> <dir_ADJ> <agreement_json> <out_json>
      For every disagreeing field: does the adjudicator's final label equal A's, B's, or neither?

Usage example: see pilot/REPORT.md ("Reproduce").
"""
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agreement  # noqa: E402
import verify  # noqa: E402


def verify_file(raw_dir, extract_dir, jf):
    record = json.loads((raw_dir / f"{jf.stem.split('.')[0]}.json").read_text())
    try:
        judgment = json.loads(jf.read_text())
    except json.JSONDecodeError as e:
        return [f"invalid JSON: {e}"]
    return verify.verify_judgment(judgment, record, [extract_dir / f"{jf.stem}.txt"])


def cmd_tasks(raw_dir, extract_dir, dir_a, dir_b, agreement_json, out_json):
    raw_dir, extract_dir, dir_a, dir_b = map(pathlib.Path, (raw_dir, extract_dir, dir_a, dir_b))
    disagreements = json.loads(pathlib.Path(agreement_json).read_text())["disagreements"]
    stems = sorted({p.stem for p in dir_a.glob("NCT*.json")} | {p.stem for p in dir_b.glob("NCT*.json")})
    out, tasks = {}, {}
    for stem in stems:
        err_a = verify_file(raw_dir, extract_dir, dir_a / f"{stem}.json") if (dir_a / f"{stem}.json").exists() \
            else ["file missing"]
        err_b = verify_file(raw_dir, extract_dir, dir_b / f"{stem}.json") if (dir_b / f"{stem}.json").exists() \
            else ["file missing"]
        fields = disagreements.get(stem, [])
        if fields or err_a:
            out[stem] = fields
            tasks[stem] = {"extract": str(extract_dir / f"{stem}.txt"), "A": str(dir_a / f"{stem}.json"),
                           "B": str(dir_b / f"{stem}.json"), "disagree": fields,
                           "verification_errors_A": err_a, "verification_errors_B": err_b}
    pathlib.Path(out_json).write_text(json.dumps({"disagreements": out, "tasks": tasks}, indent=1,
                                                 default=list) + "\n")
    n_label = sum(1 for v in out.values() if v)
    print(f"to adjudicate: {len(out)} files ({n_label} with label disagreements, "
          f"{len(out) - n_label} only for A's verification errors)")


def cmd_sides(dir_a, dir_b, dir_adj, agreement_json, out_json):
    dir_adj = pathlib.Path(dir_adj)
    disagreements = json.loads(pathlib.Path(agreement_json).read_text())["disagreements"]
    by_field, items = collections.defaultdict(collections.Counter), []
    for stem, diffs in disagreements.items():
        adj_file = dir_adj / f"{stem}.json"
        adj = agreement.labels(json.loads(adj_file.read_text())) if adj_file.exists() else {}
        for d in diffs:
            final = adj.get(d["field"], "<missing>")
            a, b = d["A"], d["B"]
            # agreement.json stores tuples as lists; compare in the same form
            norm = lambda x: json.loads(json.dumps(x, default=list))
            side = "A" if norm(final) == norm(a) else "B" if norm(final) == norm(b) else "neither"
            by_field[d["field"].split("@")[0]][side] += 1
            items.append({"file": stem, "field": d["field"], "A": a, "B": b, "ADJ": final, "side": side})
    total = collections.Counter(i["side"] for i in items)
    pathlib.Path(out_json).write_text(json.dumps({"total": total, "by_judgment": by_field, "items": items},
                                                 indent=1, default=list) + "\n")
    print(f"adjudicator sides with, per disagreeing field: {dict(total)}")
    for f, c in sorted(by_field.items()):
        print(f"  {f}: {dict(c)}")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    {"tasks": cmd_tasks, "sides": cmd_sides}[cmd](*args)


if __name__ == "__main__":
    main()
