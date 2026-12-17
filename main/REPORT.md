# Main run — report (2026-11-03)

**Question.** When a company stops a randomized trial for a business or funding reason, did the drug
work? We compare such trials with trials stopped for slow enrollment.

**Answer, in one line.** Business-stopped trials show a positive primary result twice as often as
enrollment-stopped trials: 16.0% vs 8.0%, p = 0.0005. The pre-specified adjusted analysis says this is
**mostly a trial-size effect, not hidden cures**: adjusted OR 1.29 (95% CI 0.77–2.17), p = 0.34.
Enrollment-stopped trials are small by definition. Separately, the screen produced **26 provisional
leads**: drugs with a significant efficacy result in a business-stopped trial, no FDA label found for
that condition, and no later study of the same drug in the same condition.

> **Pilot hand checkers (pilot step 7):** this report and `main/results/` include pilot trials. Do
> the hand check first.

## Design (pre-registration v1.4, amendments o–t, all committed before any result was computed)

- **Population:** randomized trials in the snapshot with two or more arm groups and a stop reason:
  3,498 trials (v1.4 p).
- **Groups:** J1 (two agents plus an adjudicator) on all 3,498 stop reasons. 857 are BUSINESS_FUNDING
  (the primary group: 440 explicit business, 156 funding, 261 unspecified sponsor decision) and 1,013
  are ENROLLMENT.
- **Sample:** all 857 primary-group trials, plus 857 enrollment trials drawn with seed 20261019
  (v1.4 t). The originally pre-registered n = 444 per group subsample (seed 20261020) is reported
  as S9.
- **Judgments, all blinded:**
  - The agents saw masked extracts with every result value hidden.
  - 1,021 trials went to agent A (Sonnet 5.5) and agent B (Opus 5.5) independently, with an Opus 5.5
    adjudicator on disagreements.
  - 677 trials had no testable primary outcome and were settled by the script screen alone (v1.4 s).
  - 16 sampled pilot trials reused their pilot judgments.
- **Rule and statistics:** `rule.py` and `analysis.py`, unchanged from the frozen pre-registration
  apart from the analysis script, which implements section 8 as written.

## Reliability and verification

| Check | Result |
|---|---|
| J1 on 3,498 stop reasons, κ A vs B | category **0.949**, subtype **0.963**; 144 adjudicated |
| Trial judgments, κ A vs B (1,494 outcome judgments, rounds 1–3) | J1 0.96, J2 0.91, J3 0.90, J4 0.95, J5 0.88, J6 0.99, J7 0.95 |
| Adjudications | 156 files. On disagreeing fields the adjudicator sided with B 252 times, A 46, neither 12 |
| Field-path and quote verification of final judgments | 1,021 / 1,021 pass. The first pass caught agent A filing errors (a file for the wrong trial) about 6 times; the adjudicators rebuilt those |
| Blinding audit (151 agent transcripts) | No agent read or wrote a file outside its task, and none used the web. 42 batches broke the "grep -F only" rule in form (pipes, loops, `cat`/`wc` on their own files) |
| Judgment rounds | Round 2: 43 trials; round 3: 15 trials. **Round 4 was not run** (credits): 1 trial lacks a main-rule result and 9 lack an S8 result (`NEEDS_JUDGMENT`, counted as not assessable) |

## H1 and H2 (main analysis, full sample)

| | Primary (business/funding) | Comparator (enrollment) |
|---|---|---|
| Trials | 857 | 857 |
| Assessable (POSITIVE + NEGATIVE + HARMFUL + CONFLICTING) | 475 (55%) | 362 (42%) |
| POSITIVE | 76 | 29 |
| NEGATIVE / HARMFUL / CONFLICTING | 381 / 17 / 1 | 327 / 6 / 0 |
| Non-inferiority or equivalence (reported separately) | 10 | 9 |
| Median enrollment (assessable trials) | 74 | 27 |
| Industry sponsor (assessable trials) | 79% | 41% |

- **H1:** 76 of 475 assessable business-stopped trials are POSITIVE, **16.0% (Wilson 95% CI
  13.0–19.6%)**. That is 8.9% of all 857.
- **H2:** 16.0% vs 8.0%, difference **+8.0 points (Newcombe 95% CI +3.5 to +12.3)**, Fisher
  p = 0.00049. By the pre-registered wording this is support for "hidden cures".
- **Secondary, adjusted (pre-specified):** a logistic regression of POSITIVE on group, phase 3,
  industry sponsor and log enrollment.
  - Group: **OR 1.29 (0.77–2.17), p = 0.34**.
  - Log enrollment: OR 1.49 (1.26–1.76), p < 0.00001.
  - Phase 3: OR 2.43 (1.51–3.92).
  - Industry: OR 1.59 (0.89–2.85).

| Sensitivity | Primary | Comparator | Difference (95% CI) | p |
|---|---|---|---|---|
| S1 industry sponsors only | 70/374 | 16/150 | +8.0 (+1.1, +13.9) | 0.026 |
| S2 explicit business subtype only | 47/236 | 29/362 | +11.9 (+6.3, +17.9) | 0.00003 |
| S3 Level A (posted analyses) only | 53/199 | 18/121 | +11.8 (+2.4, +20.1) | 0.018 |
| S4 strict first-listed outcome | 75/440 | 29/350 | +8.8 (+4.1, +13.3) | 0.0003 |
| S7 without pilot trials | 75/471 | 29/359 | +7.8 (+3.4, +12.2) | 0.0007 |
| S8 efficacy outcomes only | 75/419 | 29/332 | +9.2 (+4.3, +13.9) | 0.0003 |
| S9 the n = 444 subsample | 40/242 | 12/183 | +10.0 (+3.8, +15.9) | 0.0017; adjusted OR 1.48 (0.69–3.19) |
| S5 (MIXED added) | not run: MIXED trials were not judged | | | |

**Interpretation.** Every unadjusted comparison favors business-stopped trials. The pre-specified
adjusted model removes most of the effect, and trial size is the strongest predictor.

An **exploratory** check (not pre-registered) splits the assessable trials into thirds by enrollment
(cut points 24 and 87 participants). POSITIVE rates, primary vs comparator:

| Enrollment third | Primary | Comparator |
|---|---|---|
| Smallest | 3/108 (2.8%) | 8/173 (4.6%) |
| Middle | 16/152 (10.5%) | 7/126 (5.6%) |
| Largest | 57/215 (26.5%) | 14/63 (22.2%) |

The raw gap comes mostly from business-stopped trials being larger: they ran longer before the stop,
so they had more power. The honest reading is that **business stops do not, on average, hide more
successes than other early stops of the same size.** Nor are they a euphemism for failure: they are not
worse either. The pre-registered premise that "both groups lose power in a similar way" did not hold.
That is itself a useful methods finding for anyone who compares stop reasons.

## Leads: shelved with a signal (provisional)

Method:
- **Candidates:** 75 business-stopped randomized trials are POSITIVE on an efficacy outcome (S8).
- **Script screen** (`scripts/shortlist.py`, `scripts/shortlist_table.py`; evidence in
  `main/shortlist/evidence/`):
  - an FDA label found for the drug that names the condition;
  - a later recruiting, active or completed ClinicalTrials.gov study of the same drug name in the same
    condition.
- **Result:** 26 candidates pass both screens. The full table is in
  [shortlist/SHORTLIST.md](shortlist/SHORTLIST.md).
- **Not done:** the pre-registered agent check and the one-page briefs (budget). Name matching misses
  code names and synonyms, so treat these as leads to check, not findings.

Leads where a business reason is stated explicitly:

| Trial | Drug | Condition | Signal (efficacy outcome) |
|---|---|---|---|
| NCT05623345, NCT05905783 | izokibep | Psoriatic arthritis; hidradenitis suppurativa | ACR50 p < 0.0001; HiSCR p = 0.018 |
| NCT04115839 | filgotinib | Psoriatic arthritis | ACR20 response, p = 0.022 |
| NCT04888585 | ABBV-154 | Rheumatoid arthritis | ACR50 p < 0.001 |
| NCT03770728 | efpeglenatide | Type 2 diabetes | HbA1c change, p = 0.00005 |
| NCT04984876 | ligelizumab | Peanut allergy | Tolerated food challenge, p = 0.002 |
| NCT04815967 | rimabotulinumtoxinB | Spasticity | Ashworth scale, p = 0.0013 |
| NCT04984278 | nabiximols | MS spasticity | Muscle tone, posted analysis |
| NCT04804033 | zavegepant (oral) | Migraine prevention | Monthly migraine days |
| NCT03702920 | plasma exchange with 5% albumin (a procedure, not a drug) | Acute-on-chronic liver failure | Transplant-free survival, p = 0.021 |
| NCT04607668 | trilaciclib | Myelosuppression, colorectal cancer | Duration of severe neutropenia, p < 0.001 |
| NCT05116787 | BCX9930 | PNH | Hemoglobin change, p = 0.0007 |
| NCT05156125 | VTX002 | Ulcerative colitis | Clinical remission, p = 0.018 |
| NCT03675776 | rapastinel | Major depression | MADRS change, p = 0.0066 |
| NCT03530345 | neridronic acid | CRPS | Pain intensity, p = 0.011 |
| NCT02201524 | abrocitinib (PF-04965842) | Plaque psoriasis | PASI change, p = 0.010 |

**Caution, from the same list.** A vague stop reason can have a data or safety background. Three examples:

- **Tasquinimod** (NCT02057666): in a separate phase 3 trial, it delayed progression but did not improve survival, and the companies stopped its development in prostate cancer ([report](https://www.onclive.com/view/tasquinimod-development-in-mcrpc-halted-after-phase-iii-study-falls-short)).
- **VX-814** (NCT04167345): the sponsor stopped development because of safety and drug-level data, with raised liver enzymes in several patients ([press release](https://investors.vrtx.com/news-releases/news-release-details/vertex-provides-update-its-clinical-programs-targeting-alpha-1)).
- **Lorcaserin** in epilepsy (NCT04572243): the FDA asked for its withdrawal as a weight-loss drug in February 2020 because of a cancer risk ([FDA](https://www.fda.gov/drugs/drug-safety-communications/fda-requests-withdrawal-weight-loss-drug-belviq-belviq-xr-lorcaserin-market)). Whether that led to this stop was not checked.

These examples show why the subtype analysis (S2) and a human check matter.

*Edited 2026-12-17: the first version had a column of context that the model recalled and nobody had checked. That column is removed, and these three examples now have sources. A recount of the exploratory size table corrected one cell (middle third, primary: 16/151 became 16/152, so the thirds add up to 475). No pre-registered result changed.*

Every lead is a **research hypothesis only, not medical advice**. Each comes from a single, often
small, terminated trial. Among 475 assessable business-stopped trials, some significant results are
expected by chance.

## Deviations and limits

1. **Budget:** agent spend was $204 at list prices, 7% over B = $190. Round 4 (9 trials) and the
   agent-checked shortlist with briefs were not run.
2. **Rule-form breaches by agents** in 42 of 151 batches (pipes, loops, `cat`/`wc`/`sed` on their
   own files). The path audit found no access outside the allowed files.
3. **Masking leaks:**
   - 99 of 1,698 extracts loosely match a registry name, mostly generic words ("pill", "type",
     "protocol"). Some are real (code names, "oxaliplatin", "tamoxifen").
   - 82 extracts carry drug-suffix names (aliases or background drugs).
   - Agents flagged a few visible drug names themselves.
   - The judgments are outcome-blind either way; the leak only lets an agent recall a drug's fate.
4. **Adjudicator inconsistency** on bare "administrative reasons": one adjudicator read it as an
   unspecified sponsor decision, another as UNCLEAR. A few trials can move between groups.
5. **Same model family:** the adjudicator shares B's model (Opus) and sided with B 81% of the time,
   as the pilot predicted.
6. **The pilot hand check (step 7) is still open.**

## Cost (list prices, Claude API rates from the claude-api skill)

| Item | $ |
|---|---|
| J1: 28 agent batches + 3 adjudicators | 36.06 |
| Trial judgments: 104 agent batches, rounds 2–3 (6 batches), adjudication (10 batches) | 167.85 |
| Main-run agents, total (`main/cost_log.csv`, 151 batches) | **203.90** |
| Orchestrating session (pilot + main) | ≈ 31 |
| Pilot agents | 8.52 |
| **Total** | **≈ 243 of the $250 credits**, at list prices |

## Files

- Inputs and samples:
  - `main/frame.csv`: the 3,498 trials.
  - `main/j1/final.json`: groups.
  - `main/sample_full.csv`: main sample.
  - `main/sample.csv`: S9.
- Judgments: `main/judgments/{A,B,ADJ,final,all}`.
- Agreement and adjudication: `main/agreement.json`, `main/adjudication.json`,
  `main/adjudication_sides.json`.
- Results and analysis: `main/results/` (per trial), `main/analysis.json` (main),
  `main/analysis_s9.json` (S9).
- Shortlist: `main/shortlist/` (evidence, `candidates.json`, `SHORTLIST.md`).
- Cost: `main/cost_log.csv`.
