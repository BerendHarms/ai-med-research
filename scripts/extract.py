"""Build the masked, outcome-blind extract that the agents read (PREREGISTRATION.md section 5).

- Intervention names (and their other names and name parts) become [INTERVENTION_k].
  Placebo, sham and standard-of-care words stay visible.
- Numeric results are left out: measurement values, spreads, limits, denominators, and the
  p-values, estimates and CI limits of posted analyses. Digits in analysis comments become '#'.
- Every line is "<json path>\t<json-encoded display value>". Agents cite these paths. verify.py
  recomputes the display value with display_value() and checks the quote against it.

Usage: python3 scripts/extract.py <raw_dir> <ids_file> <out_dir>
       python3 scripts/extract.py <raw_dir> <ids_file> <out_dir> --round 2 --prior <final_judgments_dir>
       (round k: only trials where the main rule or S8 still needs judgments; writes <NCT>.r<k>.txt)
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rule  # noqa: E402

GENERIC = {
    "mg", "mcg", "ml", "tablet", "tablets", "capsule", "capsules", "injection", "injectable", "infusion",
    "oral", "dose", "doses", "dosing", "low", "high", "placebo", "matching", "matched", "standard", "care",
    "usual", "with", "the", "and", "for", "therapy", "treatment", "drug", "solution", "suspension",
    "vaccine", "cream", "gel", "ointment", "extended", "release", "plus", "combination", "arm", "group",
    "daily", "once", "twice", "weekly", "active", "control", "comparator", "saline", "vehicle", "sham",
    "procedure", "device", "behavioral", "other", "dietary", "supplement", "biological", "radiation",
    "surgery", "sodium", "hydrochloride", "intravenous", "subcutaneous", "topical", "film", "coated",
    "study", "medication", "regimen", "best", "supportive", "observation", "dummy", "phase", "part",
    "level", "cohort", "single", "multiple", "fixed", "only", "alone", "then", "followed", "maintenance",
    "induction", "acid", "chloride", "acetate", "sulfate", "phosphate", "tartrate", "maleate", "base",
    "peptide", "peptides", "antigen", "adjuvant", "hormone", "agonist", "antagonist", "inhibitor",
}
PLACEBO_LIKE = re.compile(
    r"placebo|sham|vehicle|saline|standard|usual care|supportive care|no (treatment|intervention)|observation"
    r"|control|dummy",
    re.I,
)
HIDDEN_KEYS = {
    "measurement": {"value", "spread", "lowerLimit", "upperLimit"},
    "analysis": {"pValue", "paramValue", "ciLowerLimit", "ciUpperLimit", "dispersionValue"},
}
REDACT_DIGITS = {
    "groupDescription", "nonInferiorityComment", "statisticalComment", "pValueComment",
    "estimateComment", "otherAnalysisDescription",
}
ANALYSIS_KEYS = [
    "groupIds", "groupDescription", "nonInferiorityType", "nonInferiorityComment", "testedNonInferiority",
    "statisticalMethod", "statisticalComment", "pValueComment", "paramType", "ciPctValue", "ciNumSides",
    "estimateComment", "otherAnalysisDescription",
]
OUTCOME_KEYS = ["type", "title", "description", "populationDescription", "reportingStatus", "paramType",
                "dispersionType", "unitOfMeasure", "timeFrame"]
DRUG_SUFFIX = re.compile(
    r"\b[a-z]{3,}(mab|nib|tinib|ciclib|vir|pril|sartan|olol|azole|cillin|mycin|statin|gliptin|glutide|"
    r"parin|prazole|dronate|lukast|setron|oxetine|azepam|triptan|profen|platin|taxel|rubicin|tide|zumab|"
    r"ximab|umab|cept|kinra|vastatin|floxacin|cycline|semide|thiazide|dipine|afil|sertib|lisib|parib)\b",
    re.I,
)
NOT_DRUGS = {"peptide", "peptides", "nucleotide", "polypeptide"}


# ---------------------------------------------------------------- paths

_TOKEN = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)|\[(\d+)\]")


def parse_path(path):
    tokens, pos = [], 0
    for part in path.split("."):
        for m in _TOKEN.finditer(part):
            tokens.append(m.group(1) if m.group(1) else int(m.group(2)))
    return tokens


def resolve(record, path):
    """Return the value at `path`, or raise KeyError/IndexError."""
    node = record
    for tok in parse_path(path):
        if isinstance(tok, int):
            if not isinstance(node, list):
                raise KeyError(path)
            node = node[tok]
        else:
            if not isinstance(node, dict) or tok not in node:
                raise KeyError(path)
            node = node[tok]
    return node


# ---------------------------------------------------------------- masking

def mask_terms(record):
    """Map lowercase term -> placeholder, built from the registry intervention list."""
    ivs = record["protocolSection"].get("armsInterventionsModule", {}).get("interventions", []) or []
    terms = {}
    for k, iv in enumerate(ivs, start=1):
        placeholder = f"[INTERVENTION_{k}]"
        names = [iv.get("name") or ""] + list(iv.get("otherNames") or [])
        for name in names:
            name = name.strip()
            if not name:
                continue
            if not PLACEBO_LIKE.search(name):
                terms.setdefault(name.lower(), placeholder)
            for part in re.split(r"[\s/+,;()\[\]&]+|\band\b|\bwith\b|\bplus\b", name):
                part = part.strip(" .-:").lower()
                if len(part) >= 4 and part not in GENERIC and not re.fullmatch(r"[\d.%]+(mg|mcg|ml|g)?", part) \
                        and not PLACEBO_LIKE.fullmatch(part):
                    terms.setdefault(part, placeholder)
    return terms


def _key(text):
    return re.sub(r"[\s\-]", "", text.lower())


def compile_mask(terms):
    """One regex for all terms. Spaces and hyphens inside a term are optional ("Optifree Replenish"
    also matches "OptifreeReplenish"). Only letters count as word characters at the edges, so a dose
    written right after a name ("Erlotinib150") does not stop the match."""
    if not terms:
        return None
    bodies = sorted({r"[\s\-]?".join(re.escape(tok) for tok in re.split(r"[\s\-]+", t) if tok) for t in terms},
                    key=len, reverse=True)
    return re.compile(r"(?<![A-Za-z])(" + "|".join(bodies) + r")(?![A-Za-z])", re.I)


def mask_text(text, terms, pattern=None):
    if not isinstance(text, str) or not terms:
        return text
    pattern = pattern or compile_mask(terms)
    by_key = {_key(t): ph for t, ph in terms.items()}
    return pattern.sub(lambda m: by_key[_key(m.group(1))], text)


def display_value(path, raw_value, terms, pattern=None):
    """The value as the agents see it. verify.py uses this to check quotes."""
    if isinstance(raw_value, list):
        return [display_value(path, v, terms, pattern) for v in raw_value]
    value = mask_text(raw_value, terms, pattern) if isinstance(raw_value, str) else raw_value
    last = parse_path(path)[-1]
    if isinstance(value, str) and last in REDACT_DIGITS:
        value = re.sub(r"\d", "#", value)
    return value


# ---------------------------------------------------------------- extract

def build_extract(record, include=None):
    """`include`: PRIMARY outcome indices to show. Default: the next outcomes the rule needs judged."""
    terms = mask_terms(record)
    pattern = compile_mask(terms)
    include = rule.outcomes_to_judge(record) if include is None else list(include)
    lines = [f"#judge_outcomes\t{json.dumps(include)}"]

    def emit(path):
        try:
            raw = resolve(record, path)
        except (KeyError, IndexError):
            return
        if raw is None or raw == "" or raw == []:
            return
        lines.append(f"{path}\t{json.dumps(display_value(path, raw, terms, pattern), ensure_ascii=False)}")

    ps = "protocolSection"
    for p in ["identificationModule.briefTitle", "statusModule.overallStatus", "statusModule.whyStopped",
              "conditionsModule.conditions", "designModule.phases", "designModule.designInfo.allocation",
              "designModule.designInfo.primaryPurpose", "designModule.designInfo.maskingInfo.masking"]:
        emit(f"{ps}.{p}")
    aim = record[ps].get("armsInterventionsModule", {})
    for i, arm in enumerate(aim.get("armGroups", []) or []):
        for key in ["label", "type", "description", "interventionNames"]:
            emit(f"{ps}.armsInterventionsModule.armGroups[{i}].{key}")
    for i, _ in enumerate(aim.get("interventions", []) or []):
        emit(f"{ps}.armsInterventionsModule.interventions[{i}].type")
        emit(f"{ps}.armsInterventionsModule.interventions[{i}].name")

    oms = record.get("resultsSection", {}).get("outcomeMeasuresModule", {}).get("outcomeMeasures", []) or []
    for i, om in enumerate(oms):
        if om.get("type") != "PRIMARY" or i not in include:
            continue
        base = f"resultsSection.outcomeMeasuresModule.outcomeMeasures[{i}]"
        for key in OUTCOME_KEYS:
            emit(f"{base}.{key}")
        for g, _ in enumerate(om.get("groups", []) or []):
            for key in ["id", "title", "description"]:
                emit(f"{base}.groups[{g}].{key}")
        for c, cls in enumerate(om.get("classes", []) or []):
            emit(f"{base}.classes[{c}].title")
            for k, _ in enumerate(cls.get("categories", []) or []):
                emit(f"{base}.classes[{c}].categories[{k}].title")
        for a, _ in enumerate(om.get("analyses", []) or []):
            for key in ANALYSIS_KEYS:
                emit(f"{base}.analyses[{a}].{key}")
    text = "\n".join(lines) + "\n"
    leaks = sorted({m.group(0).lower() for m in DRUG_SUFFIX.finditer(text)} - NOT_DRUGS)
    return text, terms, leaks


def read_extract(path):
    """({path: value as shown}, judge_outcomes) of an extract file."""
    shown, include = {}, []
    for line in pathlib.Path(path).read_text().splitlines():
        key, _, value = line.partition("\t")
        if key == "#judge_outcomes":
            include = json.loads(value)
        elif key:
            shown[key] = json.loads(value)
    return shown, include


def main():
    raw_dir, ids_file, out_dir = map(pathlib.Path, sys.argv[1:4])
    round_k = int(sys.argv[sys.argv.index("--round") + 1]) if "--round" in sys.argv else 1
    prior = pathlib.Path(sys.argv[sys.argv.index("--prior") + 1]) if "--prior" in sys.argv else None
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {}
    for nct_id in [line.strip() for line in open(ids_file) if line.strip()]:
        record = json.loads((raw_dir / f"{nct_id}.json").read_text())
        name, include = f"{nct_id}.txt", None
        if round_k > 1:
            judgment = json.loads((prior / f"{nct_id}.json").read_text())
            include = rule.next_round_outcomes(record, judgment)
            if not include:
                continue
            name = f"{nct_id}.r{round_k}.txt"
        text, terms, leaks = build_extract(record, include)
        (out_dir / name).write_text(text)
        report[nct_id] = {"lines": text.count("\n"), "chars": len(text), "mask_terms": len(terms),
                          "judge_outcomes": json.loads(text.split("\n", 1)[0].split("\t")[1]),
                          "possible_leaks": leaks}
    report_name = "_extract_report.json" if round_k == 1 else f"_extract_report.r{round_k}.json"
    (out_dir / report_name).write_text(json.dumps(report, indent=1) + "\n")
    if not report:  # fix 2026-11-03 (pilot 1b): crashed on an empty round
        print(f"0 extracts: no trial needs judgment round {round_k}")
        return
    n_leak = sum(1 for r in report.values() if r["possible_leaks"])
    chars = sorted(r["chars"] for r in report.values())
    print(f"{len(report)} extracts; median {chars[len(chars) // 2]} chars, max {chars[-1]}; "
          f"{n_leak} with possible drug-name leaks")


if __name__ == "__main__":
    main()
