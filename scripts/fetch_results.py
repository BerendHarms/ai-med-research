"""Fetch full ClinicalTrials.gov records (with results) into data/raw/<NCT>.json.

Blinding guard: refuses any trial in the frozen study population unless
--allow-population is given. Only the pre-registered pipeline (phase 1b and later) may pass it.

Usage: python3 scripts/fetch_results.py dryrun/dryrun_ids.txt [--allow-population] [--refresh]
"""
import argparse
import json
import pathlib
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://clinicaltrials.gov/api/v2/studies/{}?format=json"
RAW = ROOT / "data" / "raw"


def population_ids():
    manifest = json.loads((ROOT / "data" / "snapshot" / "manifest-2026-10-17.json").read_text())
    path = ROOT / "data" / "snapshot" / manifest["file"]
    return {json.loads(line)["nct_id"] for line in path.read_text().splitlines()}


def fetch(nct_id):
    req = urllib.request.Request(API.format(nct_id), headers={"User-Agent": "ai-med-research/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids_file")
    ap.add_argument("--allow-population", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()
    ids = [line.strip() for line in open(args.ids_file) if line.strip()]
    blocked = sorted(set(ids) & population_ids())
    if blocked and not args.allow_population:
        sys.exit(f"refused: {len(blocked)} IDs are in the blinded study population, e.g. {blocked[:3]}")
    RAW.mkdir(parents=True, exist_ok=True)
    fetched = 0
    for nct_id in ids:
        out = RAW / f"{nct_id}.json"
        if out.exists() and not args.refresh:
            continue
        record = fetch(nct_id)
        assert record["protocolSection"]["identificationModule"]["nctId"] == nct_id
        out.write_text(json.dumps(record))
        fetched += 1
        time.sleep(0.3)
    print(f"{len(ids)} IDs, {fetched} fetched, {len(ids) - fetched} already present")


if __name__ == "__main__":
    main()
