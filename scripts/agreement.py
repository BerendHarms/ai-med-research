"""Agreement between agent A and agent B per judgment (J1-J6), and the list of disagreements.

Usage: python3 scripts/agreement.py <judgments_dir_A> <judgments_dir_B> <out_json>
"""
import collections
import json
import pathlib
import sys


def labels(judgment):
    """Flatten one judgment into {field: hashable label}. Per-outcome fields are keyed by index."""
    j1 = judgment.get("j1") or {}
    out = {"J1.category": j1.get("category"), "J1.subtype": j1.get("subtype")}
    for o in judgment.get("outcomes") or []:
        i = o.get("outcome_index")
        j2, j4 = o.get("j2") or {}, o.get("j4") or {}
        out[f"J2@{i}"] = (j2.get("control_group_id"), tuple(sorted(j2.get("experimental_group_ids") or [])),
                          tuple(sorted(j2.get("pooled_control_group_ids") or [])))
        out[f"J3@{i}"] = (o.get("j3") or {}).get("comparison_type")
        out[f"J4@{i}"] = (j4.get("better"), j4.get("favorable_category_index"))
        out[f"J5@{i}"] = (o.get("j5") or {}).get("class_index")
        out[f"J6@{i}"] = tuple(sorted((x.get("analysis_index"), bool(x.get("one_sided"))) for x in o.get("j6") or []))
        if "j7" in o:
            out[f"J7@{i}"] = (o.get("j7") or {}).get("outcome_type")
    return out


def cohen_kappa(pairs):
    n = len(pairs)
    if n == 0:
        return None, None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    kappa = None if pe == 1 else (po - pe) / (1 - pe)
    return po, kappa


def main():
    dir_a, dir_b, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    ids = sorted({p.stem for p in dir_a.glob("NCT*.json")} & {p.stem for p in dir_b.glob("NCT*.json")})
    by_field = collections.defaultdict(list)
    disagreements = {}
    for nct in ids:
        la = labels(json.loads((dir_a / f"{nct}.json").read_text()))
        lb = labels(json.loads((dir_b / f"{nct}.json").read_text()))
        diff = []
        for key in sorted(set(la) | set(lb)):
            field = key.split("@")[0]
            a, b = la.get(key, "<missing>"), lb.get(key, "<missing>")
            by_field[field].append((repr(a), repr(b)))
            if a != b:
                diff.append({"field": key, "A": a, "B": b})
        if diff:
            disagreements[nct] = diff
    summary = {}
    for field in sorted(by_field):
        po, kappa = cohen_kappa(by_field[field])
        summary[field] = {"n": len(by_field[field]), "agreement": po, "kappa": kappa}
    out.write_text(json.dumps({"trials": len(ids), "fields": summary, "disagreements": disagreements},
                              indent=1, default=list) + "\n")
    print(f"{len(ids)} trials compared; {len(disagreements)} with at least one disagreement")
    for field, s in summary.items():
        k = "undefined" if s["kappa"] is None else f"{s['kappa']:.2f}"
        print(f"  {field:12s} n={s['n']:3d}  agreement={s['agreement']:.2f}  kappa={k}")


if __name__ == "__main__":
    main()
