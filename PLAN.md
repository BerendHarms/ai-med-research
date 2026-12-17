# AI medical research side project — plan

> **This is the original plan, kept as a record.** The pilot and the main run finished on 2026-11-03.
> See [README.md](README.md) for the results. Status lines below are from October 2026.

Started 2026-10-17. Budget: $250 Claude Code cloud credits, expiring early November 2026
(third-party reports say 4 Nov; not confirmed on an Anthropic page).

**Chosen project: the shelved-drug finder.** Phase 0 and phase 1a (local, $0) are done. No credits spent yet.
Phase 1a result: [dryrun/REPORT.md](dryrun/REPORT.md).

---

## The project in one paragraph

When a company stops a clinical trial "for business reasons", did the drug work? We read the posted
results of every terminated phase 2/3 trial that stopped for a business or funding reason, and
compare them with trials that stopped for slow enrollment. LLM agents make the judgments (which
arm is the control, which direction is better); scripts do all the statistics. Two outputs:

1. **One number:** the share of business-stopped trials with a positive primary result, against
   the enrollment-stopped comparator. A brief search found no study that measured this.
2. **A shortlist:** drugs with a real signal that nobody develops any more, each with a one-page
   brief for researchers and patient foundations. Hypotheses only — never treatment advice.

The full rule set is in [PREREGISTRATION.md](PREREGISTRATION.md) (now v1.3: adds outcome type J7, the
efficacy-only analysis S8, and two J7 definition rules from the J7 dry run, κ = 0.898). The pilot is in [pilot/PILOT.md](pilot/PILOT.md). Agents: A = Sonnet, B = Opus.

## Verified facts (2026-10-17)

- Snapshot: 7,109 terminated phase 2/3 trials with posted results (`data/snapshot/`).
- Pure business/funding keyword stratum: 1,032 trials; 725 have two or more arm groups.
- Pure enrollment keyword stratum: 1,976 trials; 1,102 have two or more arm groups.
- On 40 completed trials (outside the population), only 14 posted a p-value for the first primary
  outcome. So the rule also computes its own tests from group-level data (Level B).

## Phases and budget (17 Oct → ~3 Nov)

| Phase | Where | Cost (est.) | Done when |
|---|---|---|---|
| 0. Snapshot, pre-registration, pilot design | Local | $0 | **Done 2026-10-17** (git commit = freeze) |
| 1a. Build scripts; dry run on 40 completed trials | Local | $0 | **Done 2026-10-17**: 77 tests pass; pipeline runs end to end; 1 validity fix (pooled controls) |
| 1b. Pilot: 30 trials + 200 stop-reason strings | 1 cloud session | ~$10 | Go / no-go criteria in PILOT.md met; real cost per trial known |
| 2. Classify all 6,616 stop reasons; main run on both groups | Parallel cloud sessions | ~$150 | All trials categorized and verified |
| 3. Shortlist checks, briefs, analysis, write-up | Cloud | ~$50 | H1/H2 + sensitivity analyses done; briefs written |
| Reserve | — | ~$40 | — |

Cost figures are guesses until the pilot measures them. If the full run does not fit, the
pre-registered budget fallback takes an equal seeded subsample from each group.

## What the credits buy (verified in the Claude Code docs)

- A cloud session runs on a 4 vCPU / 16 GB RAM / 30 GB disk VM, with no GPU. The credits buy
  Claude's reading and judgment, not heavy compute. That fits this project.
- The default network level (**Trusted**) does not include the data sites. We need a **Custom**
  environment with:
  - `clinicaltrials.gov` (needed from phase 1b)
  - `api.fda.gov` (openFDA, for the shortlist check in phase 3 — expected host, confirm first)
  - `eutils.ncbi.nlm.nih.gov` and `www.ebi.ac.uk` (optional: to find papers about shortlisted drugs)
- Cloud sessions work best from a GitHub repo, so results can be pushed back. Needs a private repo.

## Repo layout

```
PLAN.md                  this file
PREREGISTRATION.md       frozen rules (v1.0, 2026-10-17; amended to v1.3 before the pilot)
pilot/PILOT.md           pilot design + agent output schema
pilot/pilot_sample.csv   the 30 pilot trials (seed 20261017)
pilot/classifier_sample.csv  200 stop-reason strings (seed 20261018)
scripts/snapshot.py      blinded population snapshot (metadata only)
scripts/strata.py        keyword strata (sampling only)
scripts/sample_pilot.py  seeded pilot sampler
scripts/power.py         power and precision tables
scripts/fetch_results.py full records into data/raw/ (refuses in-population IDs without a flag)
scripts/extract.py       masked, outcome-blind extracts for the agents
scripts/verify.py        checks agent judgments (schema, paths, quotes)
scripts/agreement.py     agent A vs B agreement (Cohen's kappa)
scripts/finalize.py      final judgments (A, or the adjudicator on disagreements; merges rounds)
scripts/rule.py          positive-signal rule (all statistics)
scripts/stats.py         Fisher exact, Welch t, z, p-value parsing (stdlib only)
scripts/dryrun_report.py summary + Level A vs Level B cross-check
prompts/                 agent and adjudicator prompts
tests/                   unit tests (python3 -m unittest discover -s tests)
dryrun/                  phase 1a dry run on 40 completed trials + REPORT.md
data/snapshot/           frozen snapshot + manifest (SHA-256)
data/raw/                full trial records (not committed)
```

## Open steps (need Beer's go)

- [ ] Private GitHub repo + push (needed for cloud sessions)
- [ ] Custom cloud environment with the domains above
- [ ] Optional: post the pre-registration on OSF for a public timestamp
- [ ] Optional: find one clinician or rare-disease foundation to sanity-check the shortlist briefs

---

## Alternatives considered

| Option | Why not chosen |
|---|---|
| **Lost Cures**: LLM extraction of treatment outcomes from rare-disease case reports, with a time-sliced test (freeze the literature at 2014; check if later-approved drugs rank high) | The bigger swing, but riskier: the model already knows which drugs later worked (leakage), and the ground-truth list takes a lot of manual work. Data size unknown. Still a good follow-up. |
| **Orphan meta-analyses**: clinical questions with several trials but no up-to-date review | Not new: otto-SR (preprint) already updated 12 Cochrane reviews in 2 days, and meta-pipe is open source. Risk-of-bias judgments need a clinician. |
| **Blood-test / biomarker ideas** (NHANES etc.) | Too close to the author's other work; high false-discovery risk. |

## Sources

- Claude Code cloud sessions: https://code.claude.com/docs/en/claude-code-on-the-web
- Cloud environments (network levels, VM specs, default domains): https://code.claude.com/docs/en/cloud-environments
- Credit promo coverage: https://bleepingcomputer.com/news/artificial-intelligence/anthropic-rolls-out-up-to-250-in-free-claude-code-credits-but-only-for-cloud-sessions
- ClinicalTrials.gov API v2: https://clinicaltrials.gov/data-api/api
- Terminated trials and posted results (Williams et al. 2015): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4444136/
- Phase III premature termination (2019): https://link.springer.com/article/10.1007/s43441-019-00050-0
- Trial termination reasons: https://www.clinicaltrialsarena.com/features/clinical-trial-terminations/
- NCATS shelved-compound program (2012): https://www.nature.com/articles/490015a
- otto-SR preprint: https://www.medrxiv.org/content/10.1101/2025.06.13.25329541.full.pdf
- meta-pipe preprint: https://arxiv.org/pdf/2606.28363
