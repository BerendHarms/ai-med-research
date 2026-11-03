"""Provisional shortlist table from the evidence files (section 9; script screen only, no agent check).

A candidate is a primary-group trial that is POSITIVE under S8. Two automatic flags approximate the two
pre-registered conditions:
  - label_mentions_condition: an FDA label found for a tested intervention name mentions a word of the
    trial's condition in its indications (approval for that condition is likely);
  - later_live_studies: later ClinicalTrials.gov studies of the same intervention name in the same
    condition with a live or completed status.
"Provisional shortlist" = neither flag. Both flags are crude (name and word matching); every entry needs
a human or agent check before it is called a shelved drug.

Usage: python3 scripts/shortlist_table.py <evidence_dir> <out_md> <out_json>
"""
import json
import pathlib
import re
import sys

STOP = {"disease", "disorder", "syndrome", "cancer", "chronic", "acute", "type", "patients", "healthy",
        "infection", "with", "and", "the", "of", "severe", "advanced", "primary", "secondary"}


def cond_words(conditions):
    words = set()
    for c in conditions:
        for w in re.findall(r"[A-Za-z][A-Za-z\-]{4,}", c):
            if w.lower() not in STOP:
                words.add(w.lower())
    return words


def summarize(ev):
    conds = ev.get("conditions") or []
    words = cond_words(conds)
    labels, apps = [], []
    for name, fda in (ev.get("openfda") or {}).items():
        for lb in fda.get("labels") or [] if isinstance(fda.get("labels"), list) else []:
            labels.append(lb.get("indications") or "")
        if isinstance(fda.get("drugsfda"), list) and fda["drugsfda"]:
            apps.append(name)
    label_hit = any(w in text.lower() for text in labels for w in words)
    later = []
    for key, studies in (ev.get("later_studies") or {}).items():
        if isinstance(studies, list):
            later += [s["nct_id"] for s in studies if s.get("nct_id") and s["nct_id"] != ev["nct_id"]]
    later = sorted(set(later))
    sig = ev.get("signal") or {}
    comps = [c for c in sig.get("comparisons") or [] if c.get("significant")]
    best = comps[0] if comps else {}
    p = best.get("p") if best.get("p") is not None else best.get("p_raw")
    return {
        "nct_id": ev["nct_id"], "title": ev.get("title"), "conditions": conds,
        "interventions": [i["name"] for i in ev.get("interventions") or []],
        "sponsor": (ev.get("sponsor") or {}).get("name"), "sponsor_class": (ev.get("sponsor") or {}).get("class"),
        "phases": ev.get("phases"), "start": ev.get("start"), "why_stopped": ev.get("why_stopped"),
        "enrollment": (ev.get("enrollment") or {}).get("count"),
        "outcome": sig.get("title"), "test": best.get("test") or ("posted" if best.get("p_raw") else None),
        "p": p, "level": best.get("level"),
        "fda_application_names": apps, "label_mentions_condition": label_hit,
        "later_live_studies": later,
        "provisional_shortlist": (not label_hit) and not later,
    }


def fmt_p(p):
    if p is None:
        return ""
    if isinstance(p, str):
        return p
    return f"{p:.2g}"


def main():
    ev_dir, out_md, out_json = map(pathlib.Path, sys.argv[1:4])
    rows = [summarize(json.loads(f.read_text())) for f in sorted(ev_dir.glob("NCT*.json"))]
    out_json.write_text(json.dumps(rows, indent=1) + "\n")
    short = [r for r in rows if r["provisional_shortlist"]]
    lines = ["# Shelved-with-a-signal candidates (provisional, script screen only)", "",
             "Research hypotheses only. Not medical advice. See main/REPORT.md for how these were found and "
             "what the flags mean. Every entry needs a human or agent check (approval status, same drug and "
             "condition, publications) before it is called a shelved drug.", "",
             f"{len(rows)} business-stopped randomized trials have a significant efficacy result (S8 POSITIVE). "
             f"{len(short)} pass both automatic screens (no FDA label found that mentions the condition, and no "
             "later live or completed ClinicalTrials.gov study of the same intervention name in the same "
             "condition).", "",
             "## Provisional shortlist", "",
             "| Trial | Intervention(s) | Condition | Phase | Sponsor | Stop reason | Outcome | Test, p |",
             "|---|---|---|---|---|---|---|---|"]
    clean = lambda s: (s or "").replace("|", "/").replace("\n", " ")
    for r in short:
        lines.append(f"| [{r['nct_id']}](https://clinicaltrials.gov/study/{r['nct_id']}) | "
                     f"{clean(', '.join(r['interventions']))[:80]} | {clean(', '.join(r['conditions']))[:60]} | "
                     f"{clean('/'.join(r['phases'] or []))} | {clean(r['sponsor'])[:40]} | {clean(r['why_stopped'])[:70]} | "
                     f"{clean(r['outcome'])[:70]} | {r['level'] or ''} {r['test'] or ''}, {fmt_p(r['p'])} |")
    lines += ["", "## Other candidates (failed a screen: likely approved for the condition, or studied later)", "",
              "| Trial | Intervention(s) | Condition | FDA label mentions condition | Later live studies |",
              "|---|---|---|---|---|"]
    for r in rows:
        if r["provisional_shortlist"]:
            continue
        lines.append(f"| [{r['nct_id']}](https://clinicaltrials.gov/study/{r['nct_id']}) | "
                     f"{clean(', '.join(r['interventions']))[:80]} | {clean(', '.join(r['conditions']))[:60]} | "
                     f"{'yes' if r['label_mentions_condition'] else 'no'} | {len(r['later_live_studies'])} |")
    out_md.write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} candidates; provisional shortlist {len(short)}")


if __name__ == "__main__":
    main()
