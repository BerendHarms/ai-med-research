"""Check agent judgments against the agent output schema (pilot/PILOT.md, v1.1) and the raw record.

For every judgment file:
- the structure and enums are valid;
- every cited path was shown in the extract and resolves in the raw record;
- every quote is an exact substring of the value as the agent saw it (extract.display_value);
- group, class, category and analysis indices exist in the cited outcome.

Usage: python3 scripts/verify.py <raw_dir> <extract_dir> <judgments_dir>   -> exit 1 on any error
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import extract as ex  # noqa: E402

J1_CATEGORIES = {"BUSINESS_FUNDING", "ENROLLMENT", "MIXED", "DATA_LINKED", "OTHER", "UNCLEAR"}
J1_SUBTYPES = {"EXPLICIT_BUSINESS", "FUNDING", "UNSPECIFIED_SPONSOR_DECISION", None}
J3_TYPES = {"SUPERIORITY", "NON_INFERIORITY", "EQUIVALENCE", "NO_CONTROL"}
J7_TYPES = {"EFFICACY", "SAFETY", "PHARMACOKINETIC", "FEASIBILITY", "OTHER"}
SCHEMA_VERSIONS = {None, "1.3"}  # None = schema 1.2 (phase 1a dry run, before J7)
GROUP_ID = re.compile(r"^OG[0-9]{3}$")


def check_evidence(ev, record, shown, where, errors, allow_null=False):
    if ev is None:
        if not allow_null:
            errors.append(f"{where}: evidence missing")
        return
    if not isinstance(ev, dict) or not isinstance(ev.get("path"), str) or not isinstance(ev.get("quote"), str):
        errors.append(f"{where}: evidence needs string 'path' and 'quote'")
        return
    path, quote = ev["path"], ev["quote"]
    if not quote.strip():
        errors.append(f"{where}: empty quote")
        return
    if len(quote) > 300:
        errors.append(f"{where}: quote longer than 300 characters")
    if path not in shown:
        errors.append(f"{where}: path not shown in the extract: {path}")
        return
    try:
        ex.resolve(record, path)
    except (KeyError, IndexError):
        errors.append(f"{where}: path does not resolve: {path}")
        return
    seen = shown[path]  # the value exactly as the agent read it in its extract
    candidates = [str(v) for v in seen] if isinstance(seen, list) else [str(seen)]
    if not any(quote in c for c in candidates):
        errors.append(f"{where}: quote not found at {path}: {quote[:60]!r}")


def read_extracts(paths):
    """Union of several extracts (round 1 + later rounds) of one trial."""
    shown, include = {}, []
    for path in paths:
        s, inc = ex.read_extract(path)
        shown.update(s)
        include += inc
    return shown, include


def verify_judgment(judgment, record, extract_paths):
    errors = []
    if isinstance(extract_paths, (str, pathlib.Path)):
        extract_paths = [extract_paths]
    shown, include = read_extracts(extract_paths)
    oms = record.get("resultsSection", {}).get("outcomeMeasuresModule", {}).get("outcomeMeasures", []) or []

    if judgment.get("nct_id") != record["protocolSection"]["identificationModule"]["nctId"]:
        errors.append("nct_id does not match the record")
    if judgment.get("agent") not in ("A", "B", "ADJUDICATOR"):
        errors.append("agent must be A, B or ADJUDICATOR")
    version = judgment.get("schema_version")
    if version not in SCHEMA_VERSIONS:
        errors.append(f"unknown schema_version {version!r}")
    needs_j7 = version == "1.3"
    j1 = judgment.get("j1") or {}
    if j1.get("category") not in J1_CATEGORIES:
        errors.append(f"j1.category invalid: {j1.get('category')}")
    if j1.get("subtype") not in J1_SUBTYPES:
        errors.append(f"j1.subtype invalid: {j1.get('subtype')}")
    if j1.get("subtype") is not None and j1.get("category") != "BUSINESS_FUNDING":
        errors.append("j1.subtype is only allowed for BUSINESS_FUNDING")
    check_evidence(j1.get("evidence"), record, shown, "j1", errors,
                   allow_null=j1.get("category") == "UNCLEAR")

    outcomes = judgment.get("outcomes")
    if not isinstance(outcomes, list):
        return errors + ["outcomes must be a list"]
    judged = [o.get("outcome_index") for o in outcomes]
    if sorted(judged) != sorted(include):
        errors.append(f"outcomes judged {judged} but the extract asks for {include}")
    for o in outcomes:
        i = o.get("outcome_index")
        where = f"outcome[{i}]"
        if not isinstance(i, int) or not 0 <= i < len(oms) or oms[i].get("type") != "PRIMARY":
            errors.append(f"{where}: not a PRIMARY outcome index")
            continue
        om = oms[i]
        group_ids = {g["id"] for g in om.get("groups", [])}
        j2 = o.get("j2") or {}
        exp, ctrl = j2.get("experimental_group_ids"), j2.get("control_group_id")
        pooled = j2.get("pooled_control_group_ids") or []
        if not isinstance(pooled, list) or not all(isinstance(g, str) and GROUP_ID.match(g) for g in pooled):
            errors.append(f"{where}.j2: pooled_control_group_ids must be a list of OGnnn ids")
            pooled = []
        if pooled and ctrl is None:
            errors.append(f"{where}.j2: pooled controls need a control_group_id")
        if set(pooled) & (set(exp or []) | {ctrl}):
            errors.append(f"{where}.j2: a pooled control is also the control or experimental")
        if not isinstance(exp, list) or not all(isinstance(g, str) and GROUP_ID.match(g) for g in exp):
            errors.append(f"{where}.j2: experimental_group_ids must be a list of OGnnn ids")
            exp = []
        bad = [g for g in exp + pooled if g not in group_ids] + ([ctrl] if ctrl and ctrl not in group_ids else [])
        if bad:
            errors.append(f"{where}.j2: unknown group ids {bad}")
        if ctrl is not None and (not isinstance(ctrl, str) or not GROUP_ID.match(ctrl)):
            errors.append(f"{where}.j2: control_group_id must be OGnnn or null")
        if ctrl in exp:
            errors.append(f"{where}.j2: control is also listed as experimental")
        for k, ev in enumerate(j2.get("evidence") or []):
            check_evidence(ev, record, shown, f"{where}.j2.evidence[{k}]", errors)
        if not j2.get("evidence"):
            errors.append(f"{where}.j2: evidence missing")

        j3 = o.get("j3") or {}
        if j3.get("comparison_type") not in J3_TYPES:
            errors.append(f"{where}.j3: invalid comparison_type {j3.get('comparison_type')}")
        # SUPERIORITY is the default type, so it may have no text to cite.
        check_evidence(j3.get("evidence"), record, shown, f"{where}.j3", errors,
                       allow_null=j3.get("comparison_type") == "SUPERIORITY")

        classes = om.get("classes") or []
        j5 = o.get("j5") or {}
        ci = j5.get("class_index")
        if ci is not None and (not isinstance(ci, int) or not 0 <= ci < len(classes)):
            errors.append(f"{where}.j5: class_index out of range")
            ci = None
        check_evidence(j5.get("evidence"), record, shown, f"{where}.j5", errors, allow_null=True)

        j4 = o.get("j4") or {}
        if j4.get("better") not in ("HIGHER", "LOWER", None):
            errors.append(f"{where}.j4: invalid better {j4.get('better')}")
        fc = j4.get("favorable_category_index")
        used_class = ci if ci is not None else (0 if classes else None)
        n_cats = len((classes[used_class].get("categories") or [])) if used_class is not None else 0
        if fc is not None and (not isinstance(fc, int) or not 0 <= fc < n_cats):
            errors.append(f"{where}.j4: favorable_category_index out of range")
        check_evidence(j4.get("evidence"), record, shown, f"{where}.j4", errors)

        analyses = om.get("analyses") or []
        for k, x in enumerate(o.get("j6") or []):
            ai = x.get("analysis_index")
            if not isinstance(ai, int) or not 0 <= ai < len(analyses):
                errors.append(f"{where}.j6[{k}]: analysis_index out of range")
            if not isinstance(x.get("one_sided"), bool):
                errors.append(f"{where}.j6[{k}]: one_sided must be true or false")
            check_evidence(x.get("evidence"), record, shown, f"{where}.j6[{k}]", errors,
                           allow_null=not x.get("one_sided"))

        if needs_j7 or "j7" in o:
            j7 = o.get("j7") or {}
            if j7.get("outcome_type") not in J7_TYPES:
                errors.append(f"{where}.j7: invalid outcome_type {j7.get('outcome_type')}")
            check_evidence(j7.get("evidence"), record, shown, f"{where}.j7", errors)
    return errors


def main():
    raw_dir, extract_dir, judgments_dir = map(pathlib.Path, sys.argv[1:4])
    total, failed = 0, 0
    for jf in sorted(judgments_dir.glob("NCT*.json")):
        total += 1
        record = json.loads((raw_dir / f"{jf.stem.split('.')[0]}.json").read_text())
        try:
            judgment = json.loads(jf.read_text())
        except json.JSONDecodeError as e:
            print(f"{jf.stem}: invalid JSON: {e}")
            failed += 1
            continue
        extracts = [extract_dir / f"{jf.stem}.txt"]
        if "." not in jf.stem and judgment.get("rounds"):  # merged final judgment: all its rounds
            extracts += sorted(extract_dir.glob(f"{jf.stem}.r*.txt"))
        errors = verify_judgment(judgment, record, extracts)
        if errors:
            failed += 1
            for e in errors:
                print(f"{jf.stem}: {e}")
    print(f"verified {total} judgment files: {total - failed} pass, {failed} fail")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
