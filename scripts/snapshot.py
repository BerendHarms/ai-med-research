"""Freeze the study population: metadata of terminated phase 2/3 trials with posted results.

Fetches registry metadata ONLY (no resultsSection), so nobody sees outcomes before
the positive-signal rule in PREREGISTRATION.md is frozen.

Usage: python3 scripts/snapshot.py            -> data/snapshot/population-<date>.jsonl + manifest
Stdlib only.
"""
import datetime
import hashlib
import json
import pathlib
import time
import urllib.parse
import urllib.request

API = "https://clinicaltrials.gov/api/v2/studies"
QUERY = "AREA[HasResults]true AND AREA[Phase](PHASE2 OR PHASE3)"
STATUS = "TERMINATED"
# Registry metadata only. Adding a results field here would break the blinding.
FIELDS = [
    "NCTId", "BriefTitle", "OverallStatus", "WhyStopped", "Phase", "StudyType",
    "LeadSponsorName", "LeadSponsorClass", "Condition", "InterventionType",
    "InterventionName", "DesignAllocation", "DesignPrimaryPurpose", "ArmGroupType",
    "EnrollmentCount", "EnrollmentType", "StartDate", "PrimaryCompletionDate",
    "CompletionDate", "ResultsFirstPostDate", "LastUpdatePostDate",
]
ROOT = pathlib.Path(__file__).resolve().parent.parent


def fetch_page(token=None):
    params = {
        "query.term": QUERY,
        "filter.overallStatus": STATUS,
        "fields": ",".join(FIELDS),
        "pageSize": "1000",
        "countTotal": "true",
    }
    if token:
        params["pageToken"] = token
    req = urllib.request.Request(
        API + "?" + urllib.parse.urlencode(params),
        headers={"User-Agent": "ai-med-research/0.1 (research snapshot)"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def flatten(study):
    p = study["protocolSection"]
    get = lambda mod, key, default=None: p.get(mod, {}).get(key, default)
    arms = get("armsInterventionsModule", "armGroups", []) or []
    ivs = get("armsInterventionsModule", "interventions", []) or []
    return {
        "nct_id": get("identificationModule", "nctId"),
        "title": get("identificationModule", "briefTitle"),
        "status": get("statusModule", "overallStatus"),
        "why_stopped": get("statusModule", "whyStopped"),
        "phases": get("designModule", "phases", []),
        "study_type": get("designModule", "studyType"),
        "allocation": get("designModule", "designInfo", {}).get("allocation"),
        "primary_purpose": get("designModule", "designInfo", {}).get("primaryPurpose"),
        "enrollment": get("designModule", "enrollmentInfo", {}),
        "sponsor": get("sponsorCollaboratorsModule", "leadSponsor", {}),
        "conditions": get("conditionsModule", "conditions", []),
        "interventions": [{"type": i.get("type"), "name": i.get("name")} for i in ivs],
        "arm_types": [a.get("type") for a in arms],
        "start_date": get("statusModule", "startDateStruct", {}).get("date"),
        "primary_completion_date": get("statusModule", "primaryCompletionDateStruct", {}).get("date"),
        "completion_date": get("statusModule", "completionDateStruct", {}).get("date"),
        "results_first_post_date": get("statusModule", "resultsFirstPostDateStruct", {}).get("date"),
        "last_update_post_date": get("statusModule", "lastUpdatePostDateStruct", {}).get("date"),
    }


def main():
    today = datetime.date.today().isoformat()
    out_dir = ROOT / "data" / "snapshot"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, token, total = [], None, None
    while True:
        page = fetch_page(token)
        total = page.get("totalCount", total)
        for s in page.get("studies", []):
            assert "resultsSection" not in s, "results leaked into the blinded snapshot"
            rows.append(flatten(s))
        token = page.get("nextPageToken")
        if not token:
            break
        time.sleep(0.5)
    rows.sort(key=lambda r: r["nct_id"])
    assert len({r["nct_id"] for r in rows}) == len(rows), "duplicate NCT IDs across pages"
    assert len(rows) == total, f"got {len(rows)} rows, API says {total}"
    path = out_dir / f"population-{today}.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    manifest = {
        "snapshot_date": today,
        "api": API,
        "query_term": QUERY,
        "overall_status": STATUS,
        "fields": FIELDS,
        "count": len(rows),
        "file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    (out_dir / f"manifest-{today}.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
