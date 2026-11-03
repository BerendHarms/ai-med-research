"""Masking check for extracts: does an extract still contain a registry intervention name?

For every extract file, take the registry intervention names and other names (protocolSection only,
no results), and the name parts that extract.mask_terms() masks. Search the extract text for each one
as a case-insensitive substring, ignoring spaces and hyphens. This is looser than the masking regex
(which needs letter boundaries), so it also finds forms such as plurals or prefixed words.
Also copies extract.py's drug-suffix flags (possible alias leaks: names the registry does not list).

Usage: python3 scripts/leak_check.py <raw_dir> <extract_dir> <out_json>
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import extract as ex  # noqa: E402


def term_pattern(term):
    """Substring match with no word-boundary test; spaces or hyphens are optional only where the
    term itself has them (so "the top" does not match "etop")."""
    tokens = [t for t in re.split(r"[\s\-]+", term) if t]
    return re.compile(r"[\s\-]?".join(re.escape(t) for t in tokens), re.I)


def registry_hits(record, text):
    body = re.sub(r"\[INTERVENTION_\d+\]", " ", text)
    hits = set()
    for term in ex.mask_terms(record):
        if len(re.sub(r"[\s\-]", "", term)) >= 4 and term_pattern(term).search(body):
            hits.add(term)
    return sorted(hits)


def main():
    raw_dir, extract_dir, out = map(pathlib.Path, sys.argv[1:4])
    report = {}
    for f in sorted(extract_dir.glob("NCT*.txt")):
        nct = f.stem.split(".")[0]
        record = json.loads((raw_dir / f"{nct}.json").read_text())
        text = f.read_text()
        suffix = sorted({m.group(0).lower() for m in ex.DRUG_SUFFIX.finditer(text)} - ex.NOT_DRUGS)
        report[f.stem] = {"registry_name_hits": registry_hits(record, text), "drug_suffix_flags": suffix}
    out.write_text(json.dumps(report, indent=1) + "\n")
    n_reg = sum(1 for r in report.values() if r["registry_name_hits"])
    n_suf = sum(1 for r in report.values() if r["drug_suffix_flags"])
    print(f"{len(report)} extracts; {n_reg} contain a registry intervention name; "
          f"{n_suf} have drug-suffix flags")
    for k, r in report.items():
        if r["registry_name_hits"] or r["drug_suffix_flags"]:
            print(f"  {k}: registry {r['registry_name_hits']} suffix {r['drug_suffix_flags']}")


if __name__ == "__main__":
    main()
