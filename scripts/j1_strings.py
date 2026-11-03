"""J1 on stop-reason strings alone (pilot step 6; task prompt prompts/j1_only.md).

  build    <classifier_csv> <input_dir> <n_batches>
           Agent input: one line per trial, "<NCT>\t<json whyStopped>", sorted by NCT id (this mixes
           the keyword strata; the stratum is never shown to the agents).
  agree    <input_dir> <dir_A> <dir_B> <out_json>
           Verify both agents; Cohen's kappa for J1.category and J1.subtype; the adjudication list
           (label disagreements, plus items where A's evidence fails verification).
  adjtask  <input_dir> <dir_A> <dir_B> <agreement_json> <out_txt>
           The adjudicator's input: one block per disputed item.
  final    <classifier_csv> <input_dir> <dir_A> <dir_B> <dir_ADJ> <agreement_json> <out_json>
           Final labels (A, or the adjudicator on the adjudication list), verification of the
           final labels, how often the adjudicator sides with A or B, keyword stratum x final category.
"""
import collections
import csv
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agreement  # noqa: E402
import verify  # noqa: E402


def read_input(input_dir):
    """{nct: why_stopped}, {nct: batch name}, in file order."""
    strings, batch_of = {}, {}
    for f in sorted(pathlib.Path(input_dir).glob("batch*.txt")):
        for line in f.read_text().splitlines():
            nct, _, value = line.partition("\t")
            strings[nct] = json.loads(value)
            batch_of[nct] = f.stem
    return strings, batch_of


def read_items(judgment_dir):
    """{nct: item} from every batch*.json in the folder, plus file-level errors."""
    items, errors = {}, []
    for f in sorted(pathlib.Path(judgment_dir).glob("*.json")):
        try:
            data = json.loads(f.read_text())
        except json.JSONDecodeError as e:
            errors.append(f"{f.name}: invalid JSON: {e}")
            continue
        for item in data.get("items") or []:
            nct = item.get("nct_id")
            if nct in items:
                errors.append(f"{f.name}: duplicate item {nct}")
            items[nct] = {**item, "_agent": data.get("agent"), "_model": data.get("model")}
    return items, errors


def check_item(item, why_stopped):
    errors = []
    j1 = (item or {}).get("j1") or {}
    cat, sub = j1.get("category"), j1.get("subtype")
    if cat not in verify.J1_CATEGORIES:
        errors.append(f"category invalid: {cat}")
    if sub not in verify.J1_SUBTYPES:
        errors.append(f"subtype invalid: {sub}")
    if sub is not None and cat != "BUSINESS_FUNDING":
        errors.append("subtype is only allowed for BUSINESS_FUNDING")
    ev = j1.get("evidence")
    if ev is None:
        if cat != "UNCLEAR":
            errors.append("evidence missing")
    elif not isinstance(ev, dict) or ev.get("path") != "whyStopped" or not isinstance(ev.get("quote"), str):
        errors.append("evidence needs path 'whyStopped' and a string quote")
    elif not ev["quote"].strip() or ev["quote"] not in why_stopped:
        errors.append(f"quote not found: {str(ev.get('quote'))[:60]!r}")
    return errors


def verify_dir(strings, judgment_dir):
    items, file_errors = read_items(judgment_dir)
    errors = {}
    for nct, s in strings.items():
        if nct not in items:
            errors[nct] = ["no item"]
            continue
        e = check_item(items[nct], s)
        if e:
            errors[nct] = e
    extra = sorted(set(items) - set(strings))
    if extra:
        file_errors.append(f"items for NCT ids not in the input: {extra}")
    return items, errors, file_errors


def label(item):
    j1 = (item or {}).get("j1") or {}
    return j1.get("category"), j1.get("subtype")


def cmd_build(csv_path, input_dir, n_batches):
    with open(csv_path, newline="") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: r["nct_id"])
    assert len({r["nct_id"] for r in rows}) == len(rows)
    out = pathlib.Path(input_dir)
    out.mkdir(parents=True, exist_ok=True)
    n = int(n_batches)
    size = -(-len(rows) // n)
    for b in range(n):
        chunk = rows[b * size:(b + 1) * size]
        (out / f"batch{b + 1}.txt").write_text(
            "".join(f"{r['nct_id']}\t{json.dumps(r['why_stopped'], ensure_ascii=False)}\n" for r in chunk))
        print(f"batch{b + 1}: {len(chunk)} strings")


def cmd_agree(input_dir, dir_a, dir_b, out_json):
    strings, _ = read_input(input_dir)
    items_a, err_a, ferr_a = verify_dir(strings, dir_a)
    items_b, err_b, ferr_b = verify_dir(strings, dir_b)
    pairs = {"J1.category": [], "J1.subtype": []}
    disputed = {}
    for nct in strings:
        (ca, sa), (cb, sb) = label(items_a.get(nct)), label(items_b.get(nct))
        pairs["J1.category"].append((repr(ca), repr(cb)))
        pairs["J1.subtype"].append((repr(sa), repr(sb)))
        fields = [{"field": f, "A": a, "B": b} for f, a, b in (("J1.category", ca, cb), ("J1.subtype", sa, sb))
                  if a != b]
        if fields or nct in err_a:
            disputed[nct] = fields
    summary = {}
    for field, p in pairs.items():
        po, kappa = agreement.cohen_kappa(p)
        summary[field] = {"n": len(p), "agreement": po, "kappa": kappa}
    confusion = collections.Counter(f"{a} / {b}" for a, b in pairs["J1.category"])
    report = {"items": len(strings), "fields": summary, "confusion_category_A_B": dict(confusion),
              "verification_errors": {"A": err_a, "B": err_b, "A_files": ferr_a, "B_files": ferr_b},
              "disagreements": disputed}
    pathlib.Path(out_json).write_text(json.dumps(report, indent=1) + "\n")
    print(f"{len(strings)} strings; verification: A {len(strings) - len(err_a)} pass / {len(err_a)} fail, "
          f"B {len(strings) - len(err_b)} pass / {len(err_b)} fail; file errors A {ferr_a} B {ferr_b}")
    for field, s in summary.items():
        k = "undefined" if s["kappa"] is None else f"{s['kappa']:.3f}"
        print(f"  {field:12s} n={s['n']}  agreement={s['agreement']:.3f}  kappa={k}")
    n_label = sum(1 for v in disputed.values() if v)
    print(f"to adjudicate: {len(disputed)} ({n_label} label disagreements, "
          f"{len(disputed) - n_label} only for A's verification errors)")


def cmd_adjtask(input_dir, dir_a, dir_b, agreement_json, out_txt):
    strings, _ = read_input(input_dir)
    items_a, err_a, _ = verify_dir(strings, dir_a)
    items_b, err_b, _ = verify_dir(strings, dir_b)
    disputed = json.loads(pathlib.Path(agreement_json).read_text())["disagreements"]
    blocks = []
    for nct in disputed:
        blocks.append("\n".join([
            f"## {nct}",
            f"whyStopped: {json.dumps(strings[nct], ensure_ascii=False)}",
            f"A: {json.dumps((items_a.get(nct) or {}).get('j1'), ensure_ascii=False)}",
            f"B: {json.dumps((items_b.get(nct) or {}).get('j1'), ensure_ascii=False)}",
            f"disagree: {json.dumps(disputed[nct])}",
            f"verification errors: A {json.dumps(err_a.get(nct, []))} B {json.dumps(err_b.get(nct, []))}",
        ]))
    pathlib.Path(out_txt).write_text("\n\n".join(blocks) + "\n")
    print(f"adjudication input: {len(blocks)} items -> {out_txt}")


def cmd_final(csv_path, input_dir, dir_a, dir_b, dir_adj, agreement_json, out_json):
    strings, _ = read_input(input_dir)
    with open(csv_path, newline="") as f:
        stratum = {r["nct_id"]: r["keyword_stratum"] for r in csv.DictReader(f)}
    items_a, _, _ = verify_dir(strings, dir_a)
    items_b, _, _ = verify_dir(strings, dir_b)
    items_adj, ferr_adj = read_items(dir_adj)
    disputed = json.loads(pathlib.Path(agreement_json).read_text())["disagreements"]
    final, errors, sides = {}, {}, collections.Counter()
    for nct, s in strings.items():
        item = items_adj.get(nct) if nct in disputed else items_a.get(nct)
        e = check_item(item, s) if item else ["no final item"]
        if e:
            errors[nct] = e
        final[nct] = {"category": label(item)[0], "subtype": label(item)[1],
                      "source": "ADJUDICATOR" if nct in disputed else "A"}
        for d in disputed.get(nct, []):
            adj = label(item)[0 if d["field"] == "J1.category" else 1]
            sides["A" if adj == d["A"] else "B" if adj == d["B"] else "neither"] += 1
    missing_adj = sorted(set(disputed) - set(items_adj))
    by_stratum = collections.defaultdict(collections.Counter)
    for nct, v in final.items():
        by_stratum[stratum[nct]][v["category"]] += 1
    report = {"items": len(final), "verification_errors": errors, "adjudicator_file_errors": ferr_adj,
              "missing_adjudications": missing_adj,
              "adjudicator_sides_with_per_field": dict(sides),
              "final_category_by_keyword_stratum": {k: dict(v) for k, v in sorted(by_stratum.items())},
              "final": final}
    pathlib.Path(out_json).write_text(json.dumps(report, indent=1) + "\n")
    print(f"final labels: {len(final)}; verification: {len(final) - len(errors)} pass / {len(errors)} fail; "
          f"missing adjudications: {missing_adj}")
    print(f"adjudicator sides with (per disagreeing field): {dict(sides)}")
    for k, v in sorted(by_stratum.items()):
        print(f"  keyword {k:16s} -> {dict(v)}")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    {"build": cmd_build, "agree": cmd_agree, "adjtask": cmd_adjtask, "final": cmd_final}[cmd](*args)


if __name__ == "__main__":
    main()
