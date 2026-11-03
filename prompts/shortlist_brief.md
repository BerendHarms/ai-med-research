# Shortlist check and briefs (phase 3, PREREGISTRATION.md section 9 and v1.4 r)

You check candidate drugs for the "shelved with a signal" shortlist and write a one-page brief for each
drug that qualifies. The analysis is finished; you may now see drug names and results.

## Input

One evidence file per candidate trial (`main/shortlist/evidence/<NCT>.json`), made by
`scripts/shortlist.py`. Each candidate is a primary-group trial (stopped for a business or funding
reason, per the pre-registered J1 classification) whose efficacy result is POSITIVE under the
pre-registered rule (S8): a comparison significant at alpha 0.05 / m (Bonferroni) in the favorable
direction. The file has the registry facts, the significant comparison(s), openFDA results
(Drugs@FDA applications, label indications) and later ClinicalTrials.gov studies of the same
intervention in the same condition.

## Shortlist rule (both must hold at the snapshot date, 2026-10-17)

1. **Not approved for that condition.** Use the openFDA evidence: is there an FDA label whose
   indication covers this condition for this drug? A drug approved for other conditions still
   qualifies. Note EMA approval if you can check it (https://www.ema.europa.eu, if reachable).
2. **No later study of the same drug in the same condition** on ClinicalTrials.gov with status
   recruiting, active not recruiting, enrolling by invitation, not yet recruiting, or completed.
   Judge "same drug" and "same condition" from the candidate list in the evidence file; you may run
   further ClinicalTrials.gov API v2 queries (`https://clinicaltrials.gov/api/v2/studies?...`) with
   `curl` to check synonyms or code names.

A device, procedure, behavioral or dietary intervention is checked the same way where it applies
(condition 1 then means market clearance or approval for that use).

## What to write

1. `main/shortlist/decisions.json`: a list with one object per candidate:
   `{"nct_id", "intervention", "condition", "approved_for_condition": "yes"|"no"|"unclear",
   "approval_evidence", "later_live_studies": [NCT ids], "shortlisted": true|false, "reason"}`.
2. For each shortlisted drug, `main/shortlist/briefs/<NCT>.md`, at most one page:
   - **Drug and condition**, the trial (NCT id, phase, sponsor, years, enrollment), and why it stopped
     (quote the stop reason).
   - **The signal:** the outcome, the groups compared, and the posted or computed test result, exactly
     as the evidence file gives them. Do not compute new statistics.
   - **What is known since:** later studies found, approval status, and up to three relevant
     publications if you can find them (PubMed E-utilities,
     `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=...`). Cite PMIDs.
     Say plainly when you found nothing.
   - **Caveats:** a single terminated trial, often small; a significant primary outcome in an early
     stopped trial can be a chance finding (the study tests many trials, so some POSITIVE results are
     expected by chance alone); surrogate outcomes; the reason the program really ended may be
     unstated.
   - **Next step a researcher could take** (for example: obtain the full data from the sponsor,
     check for a publication, design a confirmatory trial).
   - A line at the top: *Research hypothesis only. Not medical advice.*
3. Keep to facts in the evidence and the sources you cite. Do not speculate about efficacy beyond the
   posted data. Do not contact anyone.
