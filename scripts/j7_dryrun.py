"""Check a J7-only dry run: verify both agents' files, compute Cohen's kappa for J7, and preview S8
on the phase 1a final judgments using the J7 labels both agents agree on.

Usage: python3 scripts/j7_dryrun.py <raw_dir> <extract_dir> <final_judgments_dir> <dir_A> <dir_B> <out_json>
"""
import collections
import copy
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agreement  # noqa: E402
import extract as ex  # noqa: E402
import rule  # noqa: E402
import verify  # noqa: E402


def check_file(path, extract_path, record):
    errors = []
    try:
        j = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        return None, [f"cannot read: {e}"]
    shown, include = ex.read_extract(extract_path)
    if j.get("nct_id") != record["protocolSection"]["identificationModule"]["nctId"]:
        errors.append("nct_id does not match")
    got = [o.get("outcome_index") for o in j.get("outcomes") or []]
    if sorted(got) != sorted(include):
        errors.append(f"outcomes {got} but the extract asks for {include}")
    for o in j.get("outcomes") or []:
        j7 = o.get("j7") or {}
        where = f"outcome[{o.get('outcome_index')}].j7"
        if j7.get("outcome_type") not in verify.J7_TYPES:
            errors.append(f"{where}: invalid outcome_type {j7.get('outcome_type')}")
        verify.check_evidence(j7.get("evidence"), record, shown, where, errors)
    return j, errors


def main():
    raw, extracts, final, dir_a, dir_b, out = map(pathlib.Path, sys.argv[1:7])
    files = [f for f in sorted(extracts.glob("NCT*.txt")) if ex.read_extract(f)[1]]
    labels = {"A": {}, "B": {}}
    errors = {}
    for f in files:
        nct = f.stem.split(".")[0]
        record = json.loads((raw / f"{nct}.json").read_text())
        for name, d in (("A", dir_a), ("B", dir_b)):
            j, errs = check_file(d / f"{f.stem}.json", f, record)
            if errs:
                errors[f"{name}:{f.stem}"] = errs
            for o in (j or {}).get("outcomes") or []:
                labels[name][(nct, o.get("outcome_index"))] = (o.get("j7") or {}).get("outcome_type")

    keys = sorted(set(labels["A"]) & set(labels["B"]))
    pairs = [(labels["A"][k], labels["B"][k]) for k in keys]
    po, kappa = agreement.cohen_kappa(pairs)
    confusion = collections.Counter(f"{a} / {b}" for a, b in pairs)
    disagreements = [{"nct_id": k[0], "outcome_index": k[1], "A": labels["A"][k], "B": labels["B"][k]}
                     for k in keys if labels["A"][k] != labels["B"][k]]
    by_type = {name: collections.Counter(labels[name].values()) for name in labels}

    # S8 preview: add the agreed J7 labels to the phase 1a final judgments.
    preview, main_vs_type = collections.Counter(), collections.Counter()
    for jf in sorted(final.glob("NCT*.json")):
        nct = jf.stem
        record = json.loads((raw / f"{nct}.json").read_text())
        judgment = copy.deepcopy(json.loads(jf.read_text()))
        agreed = True
        for o in judgment["outcomes"]:
            a, b = labels["A"].get((nct, o["outcome_index"])), labels["B"].get((nct, o["outcome_index"]))
            if a is None or a != b:
                agreed = False
            o["j7"] = {"outcome_type": a}
        if not agreed:
            preview["J7 DISAGREED"] += 1
            continue
        judgment["schema_version"] = "1.3"
        res = rule.evaluate_trial(record, judgment)
        eff = res["efficacy_only"]
        preview[f"{eff['category']}" + (f" ({eff['reason']})" if eff.get("reason") else "")] += 1
        if res.get("outcome_index") is not None:
            t = labels["A"].get((nct, res["outcome_index"]))
            main_vs_type[f"main {res['category']} on {t}"] += 1

    report = {"files": len(files), "outcomes_compared": len(pairs), "agreement": po, "kappa": kappa,
              "by_type": by_type, "confusion": confusion, "disagreements": disagreements,
              "verification_errors": errors, "s8_preview_on_agreed_labels": preview,
              "main_result_by_outcome_type": main_vs_type}
    out.write_text(json.dumps(report, indent=1) + "\n")
    print(f"files: {len(files)}; outcomes compared: {len(pairs)}; verification errors in {len(errors)} files")
    fmt = lambda x: "undefined" if x is None else f"{x:.3f}"
    print(f"J7 agreement {fmt(po)}; Cohen's kappa {fmt(kappa)}")
    for name in ("A", "B"):
        print(f"  {name} types: {dict(by_type[name])}")
    for d in disagreements:
        print(f"  disagree: {d['nct_id']} outcome {d['outcome_index']}: A={d['A']} B={d['B']}")
    print("S8 preview (agreed labels):", dict(preview))
    print("main-rule result by outcome type:", dict(main_vs_type))
    for k, v in errors.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
