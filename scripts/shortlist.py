"""Shortlist evidence (PREREGISTRATION.md section 9, sources per v1.4 r).

For every primary-group trial that is POSITIVE under S8 (efficacy outcome), collect:
  - registry facts: title, conditions, phases, sponsor, dates, stop reason, interventions, arm groups;
  - the significant favorable comparison(s) of the S8 outcome (from the rule output);
  - openFDA: Drugs@FDA applications and label indications for each tested intervention name;
  - ClinicalTrials.gov: later studies (start after this trial's start) of the same intervention in the
    same condition with status RECRUITING, ACTIVE_NOT_RECRUITING, ENROLLING_BY_INVITATION,
    NOT_YET_RECRUITING or COMPLETED.
An agent then judges the two shortlist conditions from this evidence and writes the briefs.

Usage: python3 scripts/shortlist.py <sample_csv> <raw_dir> <results_dir> <out_dir>
"""
import csv
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import extract as ex  # noqa: E402
import rule  # noqa: E402

UA = {"User-Agent": "ai-med-research/0.1"}
LIVE = ["RECRUITING", "ACTIVE_NOT_RECRUITING", "ENROLLING_BY_INVITATION", "NOT_YET_RECRUITING", "COMPLETED"]


def get_json(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code}
    except Exception as e:  # network trouble is recorded, not fatal
        return {"_error": str(e)}


def tested_names(record):
    ivs = record["protocolSection"].get("armsInterventionsModule", {}).get("interventions", []) or []
    out = []
    for iv in ivs:
        name = (iv.get("name") or "").strip()
        if not name or ex.PLACEBO_LIKE.search(name):
            continue
        out.append({"type": iv.get("type"), "name": name, "other_names": iv.get("otherNames") or []})
    return out


def openfda(name):
    q = urllib.parse.quote(f'"{name}"')
    apps = get_json(f"https://api.fda.gov/drug/drugsfda.json?search=openfda.generic_name:{q}+openfda.brand_name:{q}"
                    f"&limit=5")
    time.sleep(0.3)
    labels = get_json(f"https://api.fda.gov/drug/label.json?search=openfda.generic_name:{q}+openfda.brand_name:{q}"
                      f"&limit=3")
    time.sleep(0.3)
    app_rows = [{"application": a.get("application_number"), "sponsor": a.get("sponsor_name"),
                 "brand": (a.get("openfda") or {}).get("brand_name"),
                 "products": [p.get("brand_name") for p in a.get("products", [])][:5],
                 "first_approval": min((s.get("submission_status_date") for s in a.get("submissions", [])
                                        if s.get("submission_status_date")), default=None)}
                for a in apps.get("results", [])] if "results" in apps else apps
    label_rows = [{"generic": (lb.get("openfda") or {}).get("generic_name"), "brand": (lb.get("openfda") or {}).get(
                   "brand_name"), "indications": " ".join(lb.get("indications_and_usage", []))[:1500]}
                  for lb in labels.get("results", [])] if "results" in labels else labels
    return {"drugsfda": app_rows, "labels": label_rows}


def later_studies(name, condition, start):
    params = {"query.intr": name, "query.cond": condition, "filter.overallStatus": ",".join(LIVE),
              "pageSize": "50", "fields": "NCTId,BriefTitle,OverallStatus,StartDate,Phase,InterventionName,Condition"}
    data = get_json("https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode(params))
    time.sleep(0.3)
    rows = []
    for s in data.get("studies", []):
        ps = s.get("protocolSection", {})
        st = (ps.get("statusModule", {}).get("startDateStruct") or {}).get("date")
        if start and st and st <= start:
            continue
        rows.append({"nct_id": ps.get("identificationModule", {}).get("nctId"),
                     "title": ps.get("identificationModule", {}).get("briefTitle"),
                     "status": ps.get("statusModule", {}).get("overallStatus"), "start": st,
                     "phases": ps.get("designModule", {}).get("phases"),
                     "interventions": [i.get("name") for i in ps.get("armsInterventionsModule", {}).get(
                         "interventions", [])],
                     "conditions": ps.get("conditionsModule", {}).get("conditions")})
    return rows if "studies" in data else data


def signal(record, res):
    eff = res.get("efficacy_only") or {}
    i = eff.get("outcome_index")
    om = rule.outcome(record, i)
    po = next((o for o in res.get("per_outcome", []) if o["outcome_index"] == i), None)
    if po is None:  # S8 used a later outcome than the main rule; not in per_outcome
        po = {}
    groups = {g["id"]: g.get("title") for g in om.get("groups", [])}
    return {"outcome_index": i, "title": om.get("title"), "time_frame": om.get("timeFrame"),
            "param_type": om.get("paramType"), "unit": om.get("unitOfMeasure"), "groups": groups,
            "comparisons": [{k: c.get(k) for k in ("level", "groups", "controls", "significant", "direction", "p",
                                                   "p_raw", "test", "ci")} for c in po.get("comparisons", [])],
            "threshold": po.get("threshold")}


def main():
    sample_csv, raw_dir, results_dir, out_dir = map(pathlib.Path, sys.argv[1:5])
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(sample_csv, newline="") as f:
        sample = [r for r in csv.DictReader(f) if r["group"] == "PRIMARY"]
    picked = []
    for s in sample:
        res = json.loads((results_dir / f"{s['nct_id']}.json").read_text())
        if (res.get("efficacy_only") or {}).get("category") == "POSITIVE":
            picked.append((s, res))
    for s, res in picked:
        nct = s["nct_id"]
        record = json.loads((raw_dir / f"{nct}.json").read_text())
        ps = record["protocolSection"]
        conditions = ps.get("conditionsModule", {}).get("conditions", [])
        start = (ps.get("statusModule", {}).get("startDateStruct") or {}).get("date")
        names = tested_names(record)
        evidence = {
            "nct_id": nct, "title": ps["identificationModule"].get("briefTitle"),
            "official_title": ps["identificationModule"].get("officialTitle"), "conditions": conditions,
            "phases": ps.get("designModule", {}).get("phases"),
            "sponsor": ps.get("sponsorCollaboratorsModule", {}).get("leadSponsor"),
            "start": start, "completion": (ps.get("statusModule", {}).get("completionDateStruct") or {}).get("date"),
            "why_stopped": ps.get("statusModule", {}).get("whyStopped"),
            "enrollment": ps.get("designModule", {}).get("enrollmentInfo"),
            "arm_groups": ps.get("armsInterventionsModule", {}).get("armGroups"),
            "interventions": names, "signal": signal(record, res), "j1_subtype": s["j1_subtype"],
            "openfda": {}, "later_studies": {},
        }
        for iv in names:
            for name in [iv["name"]] + iv["other_names"][:2]:
                if re.search(r"[A-Za-z]{4,}", name):
                    evidence["openfda"][name] = openfda(name)
            for cond in conditions[:2]:
                evidence["later_studies"][f"{iv['name']} | {cond}"] = later_studies(iv["name"], cond, start)
        (out_dir / f"{nct}.json").write_text(json.dumps(evidence, indent=1) + "\n")
        print(f"{nct}: {len(names)} interventions, conditions {conditions[:2]}")
    print(f"{len(picked)} primary-group trials POSITIVE under S8")


if __name__ == "__main__":
    main()
