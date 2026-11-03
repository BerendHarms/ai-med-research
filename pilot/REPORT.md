# Phase 1b pilot — report (2026-11-03)

**Bottom line:** steps 1–6 of [PILOT.md](PILOT.md) ran end to end on the 30 pilot trials and the 200
stop-reason strings. The agents are reliable (every κ ≥ 0.81) and every final judgment passes
verification. **Two criteria are not met**, and both need a decision from Beer before any main run:

1. **Assessable share 27% (8 of 30)**, below the 30% re-plan line. The 95% CI is wide (14–44%).
2. **Projected main-run cost ≈ $454 at API list prices**, against a $150 limit. So the budget fallback
   applies (PREREGISTRATION.md section 11).

The hand check (step 7) has not been done. The main run was not started. No rule, prompt or
pre-registration text was changed.

> **Hand checkers (step 7): read only this report, PILOT.md, `pilot_sample.csv` and `handcheck_ids.txt`
> before you do the hand check.** Everything else under `pilot/` is pipeline output: results,
> judgments, agreement and adjudication files, `summary.json`, extracts and batch lists. To keep this
> report blind, it gives no per-trial results, no POSITIVE/NEGATIVE split, and no per-trial details
> of hand-check trials. Get the raw records with
> `python3 scripts/fetch_results.py pilot/handcheck_ids.txt --allow-population`.

## Hand-check subset (seed 20261021)

`scripts/sample_handcheck.py` drew these from `pilot_sample.csv` in its posted row order
(`random.Random(20261021).sample(ids, 10)`), saved in `handcheck_ids.txt`:

NCT03705962, NCT03311334, NCT04748783, NCT02927366, NCT00072280, NCT02605863, NCT04778410,
NCT00634010, NCT01368211, NCT04564339

## Go / no-go table

| Measure | Go if | Result | Verdict |
|---|---|---|---|
| Cohen's κ, A (Sonnet) vs B (Opus), per judgment J1–J7 (trials; J1 also on 200 strings) | ≥ 0.6 for every judgment | Trials, round 1: J1 category 1.00 and subtype 1.00 (n = 30 trials); J2 0.85 (n = 25 outcomes); J3, J4, J5, J6, J7 1.00 (n = 25). All rounds: J2 0.81 (n = 26). Strings: J1 category **0.956**, subtype **0.989** (n = 200) | **GO** (see the note on small n below) |
| Adjudicator (Opus) sides with A vs B | Reported | Trials: 4 disagreeing fields; A 3, B 1. Strings: 8 disagreeing fields in 7 items; B 6, A 2 | Reported |
| Share of trials whose main-rule outcome is not EFFICACY (J7); S8 categories | Reported | 0 of 8 assessable trials rest on a non-efficacy outcome (all 8 are EFFICACY, all on the first primary outcome). S8: 8 assessable, 22 NOT_ASSESSABLE (UNSUPPORTED_PARAM 8, NO_ASSESSABLE_EFFICACY_OUTCOME 8, NO_CONTROL 5, NO_EFFICACY_OUTCOME 1) | Reported |
| Field-path and quote verification after adjudication | 100% pass | Final trial judgments 30/30 pass, including the merged round 2. Final string labels 200/200. First pass, before adjudication: A 31/31 files, B 31/31 files, strings 200/200 for each agent | **GO** |
| Hand check: same final category as the pipeline | ≥ 9 of 10 | Not done (step 7, Beer + a local session) | **PENDING** |
| Assessable share (POSITIVE + NEGATIVE + HARMFUL + CONFLICTING) | Reported; below 30% → re-plan | **8 / 30 = 27%** (Wilson 95% CI 14–44%). Business stratum 5/20, enrollment stratum 3/10 | **Below 30% → re-plan** |
| Level A share, Level B share, NOT_ASSESSABLE by reason | Reported | Of the 8 assessable: Level A 4, Level B 4. NOT_ASSESSABLE 22: NO_CONTROL 14, UNSUPPORTED_PARAM 8. Level B engine vs the sponsors' own posted analyses: 4 of 4 same significance call | Reported |
| Masking leaks: extracts that still contain a registry intervention name | Reported; fix before the main run | **0 of 30** contain a registry name. The loose check also matched 2 generic words that are parts of registry names ("transfusion", "rinse"); these are not identifying. **1 alias leak:** the stop reason of NCT04594694 names the brand "Ocaliva" and the company "Intercept" | Reported; fix still to do |
| Cost per trial; projected main-run cost | ≤ $150, else budget fallback | $0.173 per trial, $0.0167 per string (list prices). **Projected ≈ $454** (J1 $110 + trials $343), before orchestration | **Over → budget fallback** |

**Note on small n.** The κ = 1.00 values rest on few non-default labels. J3 had no non-inferiority or
equivalence outcome at all (10 SUPERIORITY, 16 NO_CONTROL). J5 picked a class only twice, and J6 said
one-sided only twice. J7 used only EFFICACY (18) and SAFETY (8). So the pilot shows that these
judgments are consistent on common cases, not on rare ones.

## Why 22 of 30 trials are not assessable

| Cause | Trials | Reason code |
|---|---|---|
| No measurements posted for any primary outcome (outcome listed, but no classes or `paramType`) | 9 | UNSUPPORTED_PARAM 6, NO_CONTROL 3 (outcome lists one group) |
| Primary outcomes report only one group | 2 | NO_CONTROL |
| Only a median, or a number that is not a percentage of participants | 2 | UNSUPPORTED_PARAM |
| Both agents found no control arm (dose cohorts, crossover, single-drug cohorts) | 9 | NO_CONTROL |

The first 13 rows were decided by the script screen, with no agent judgment. All 10 non-randomized
pilot trials are NO_CONTROL. Among the 20 randomized trials, 8 are assessable (40%).

By chance the pilot sample has more non-randomized trials (10 of 30, 33%) than the two frames
(339 of 1,827 multi-arm trials, 19%). Reweighting the pilot by allocation gives an assessable share
of about 32–33% (business about 30%, enrollment about 36%). This is a post-hoc look at very small
numbers. It does not replace the pre-registered criterion, but it is relevant to the re-plan.

**Reason codes.** For an outcome with no measurements, the rule gives UNSUPPORTED_PARAM (two or more
groups) or NO_CONTROL (one group). NO_RESULTS_DATA would describe these trials better. The category
(NOT_ASSESSABLE) is the same either way. I did not change it: that is a choice of reason codes under
section 7.3, so it is Beer's call (an amendment if it is changed).

## J1 on the 200 stop-reason strings

Final labels (A where A and B agree, else the adjudicator), by keyword stratum (40 strings each):

| Keyword stratum | Final J1 category |
|---|---|
| BUSINESS_FUNDING | BUSINESS_FUNDING 38, DATA_LINKED 1, OTHER 1 |
| ENROLLMENT | ENROLLMENT 38, BUSINESS_FUNDING 1, OTHER 1 |
| MIXED | MIXED 27, BUSINESS_FUNDING 7, ENROLLMENT 6 |
| DATA_MENTION | DATA_LINKED 27, BUSINESS_FUNDING 7, ENROLLMENT 4, OTHER 1, UNCLEAR 1 |
| OTHER | OTHER 20, DATA_LINKED 8, ENROLLMENT 4, BUSINESS_FUNDING 4, UNCLEAR 4 |

A and B disagreed on 7 strings. The pairs (A / B): OTHER / DATA_LINKED 2, ENROLLMENT / DATA_LINKED 1,
OTHER / ENROLLMENT 1, OTHER / UNCLEAR 1, BUSINESS_FUNDING / OTHER 1, MIXED / ENROLLMENT 1. The
keyword strata miss many business stops: scaled to the snapshot, the J1 primary group would be about
1,560 trials, against 1,032 in the keyword stratum. This estimate comes from 40-string samples, so it
is rough.

In the trial pilot, J1 put 2 of the 20 business-stratum trials in DATA_LINKED (a business decision
tied to an FDA clinical hold) and 1 in MIXED. It put 1 of the 10 enrollment-stratum trials in
BUSINESS_FUNDING (the drug maker stopped developing the drug) and 2 in MIXED.

## Cost

Tokens come from the subagent transcripts: each API message counted once, with input, cache write,
cache read and output kept apart. All 13 batches are in [cost_log.csv](cost_log.csv). Prices are the
Claude API list prices from the claude-api skill (cached 2026-10-06), per million tokens:

| Model | Input | Output | Cache read | Cache write (5-minute) |
|---|---|---|---|---|
| Sonnet 5.5 | $2 | $10 | $0.20 | $2.50 |
| Opus 5.5 | $4 | $20 | $0.20 | $5.00 |

| Step | Batches | Tokens | List price |
|---|---|---|---|
| Trials, agent A (Sonnet), 2 × 15 | 2 | 1,091,722 | $1.08 |
| Trials, agent B (Opus), 2 × 15 | 2 | 2,771,217 | $2.85 |
| Round 2 (1 file), A and B | 2 | 442,918 | $0.46 |
| Trial adjudicator (Opus), rounds 1 and 2 | 2 | 771,388 | $0.81 |
| Strings, A, 2 × 100 | 2 | 412,417 | $0.67 |
| Strings, B, 2 × 100 | 2 | 956,412 | $2.23 |
| String adjudicator (Opus) | 1 | 448,368 | $0.44 |
| **Subagents, total** | 13 | 6,894,442 | **$8.52** |
| Orchestrator (this session, Opus), up to writing this report | — | ≈ 19M, mostly cache reads | ≈ $8.50 |

Of the subagent cost, 47% is cache writes, 39% output and 13% cache reads. Each subagent starts by
writing about 54,000 tokens of fixed context (system prompt and tools). So larger batches (30 trials,
300 strings) would save roughly 10–15%, not more. The dry run's estimate of 0.6–0.8 million tokens
counted only the harness's per-agent figure. That figure is 1.2 million here; the billed tokens,
counting every cache read, are 6.9 million.

**Main-run projection** (`scripts/cost_projection.py`, output in `cost_projection.json`):

- J1 on all 6,616 stop reasons: 6,616 × $0.0167 ≈ **$110**.
- Trial judgments: about 1,085 multi-arm trials in the primary group, plus an equal-size enrollment
  comparator of about 900 multi-arm trials. That is about 1,990 trials × $0.173 ≈ **$343**. Single-arm
  trials cost nothing, because the script screens them out.
- **Total ≈ $454 for the agents**, plus orchestration (pilot: ≈ $8 for 13 batches plus all setup; a
  main run with about 300 batches might need $15–35, a rough guess).

This is **over the $150 limit**, so the pre-registered budget fallback applies:
n = floor(budget / (2 × cost per trial)).

- If the $150 covers trial judgments only: **n = 433 per group**. At 27% that is about 117 assessable
  trials per group; the power table's n = 100 column gives a minimum detectable difference of +15 to +20
  points.
- If J1 on all strings must also come out of the $150: **n = 114 per group**, about 31 assessable per
  group. That is too few for H2.

PREREGISTRATION.md section 11 does not say which of the two is meant. That is a decision for Beer.

**Caveats.** (1) Claude Code cloud credits may not be billed at API list prices. I cannot see the
credit balance from inside the session. Please compare the balance before and after this session with
the ≈ $17 list-price estimate (subagents plus orchestrator); PILOT.md asks for that. (2) PLAN.md says
the credits expire around 4 November (unconfirmed). Today is 3 November.

## Script changes during the pilot

The positive-signal rule (`rule.py`), `verify.py`, `agreement.py`, `finalize.py` and the prompts are
unchanged.

| Script | Change | Why |
|---|---|---|
| `extract.py` | **Fix:** a round with no trials left to judge now prints "0 extracts" instead of crashing (an index error on an empty list). Test added; the round-3 check was then re-run (no trial needs round 3). | Broke at the round-3 check |
| New: `sample_handcheck.py` | Draws the hand-check subset (seed 20261021) | Step "hand-check subset" |
| New: `leak_check.py` | Searches every extract for registry intervention names (loose substring match) and copies the drug-suffix flags. The first version joined words across spaces ("the top" matched "etop"); fixed before use | Masking-leak measure |
| New: `j1_strings.py` | Builds the string batches (sorted by NCT ID, strata not shown); verifies; κ; adjudication input; final labels and sides. A unit test caught an unpacking bug in `final` before its first use | Step 6 |
| New: `adjudication.py` | Adjudication list (label disagreements plus A's verification failures) and adjudicator-sides count | Step 4 |
| New: `pilot_summary.py` | Aggregate measures only; it writes the category split to `summary.json` and does not print it | Report |
| New: `subagent_usage.py` | Tokens and a file-access audit from each subagent transcript | Cost log, blinding audit |
| New: `cost_projection.py` | List-price cost and the main-run projection | Cost |
| New: `prompts/j1_only.md` | Task wrapper for J1 on bare strings. The J1 rule itself is in `agent_judgment.md`, unchanged | Step 6 |

Tests: 98 pass (`python3 -m unittest discover -s tests`), 10 of them new in `tests/test_pilot_tools.py`.

## Blinding

- I (the orchestrating session) did not open any raw record or any per-trial rule output. To check
  the screen, I read structural fields only: `paramType`, `dispersionType`, group counts, whether
  classes and analysis keys exist, `reportingStatus`. I also read aggregate counts, a few stop-reason
  lines, the three masking hits in context, and the outcome-blind agent judgments on disagreeing fields.
- The agents read only masked, outcome-blind extracts (or bare stop reasons). Their file access was
  audited from the transcripts: all reads and writes in all 13 batches were on the files their task
  named. Three batches broke the "grep -F only" rule in form: two used a shell `for` loop over
  `grep -F` on their own extract, and one adjudicator piped `grep -F` into `cut`. None touched another
  file.
- Models, as recorded in the transcripts: A = `claude-sonnet-5-5`, B and adjudicator = `claude-opus-5-5`.
- The exact task messages are in `pilot/tasks/`. A and B ran in parallel and did not see each other's
  folders.

## Points for Beer before the prompts are frozen (not changed)

1. **Randomized-withdrawal designs (J2).** In NCT01946880, A took the arm that keeps the drug as the
   control and B took the withdrawal arm. The adjudicator chose B ("no intervention" control). This
   decides the direction, so `agent_judgment.md` could say it explicitly.
2. **Groups with no participants (J2).** In one trial, A and B differed three times on whether an
   empty cohort counts as experimental. It did not change the category. The prompt could say to leave
   out groups with no participants.
3. **One-word field values as quotes.** "SUPERIORITY" is a one-word field. `verify.py` accepts it,
   but the prompt asks for 2–12 words.
4. **Reason code** for outcomes with no measurements (see above).
5. **Alias leak** ("Ocaliva"): a brand-name list (for example RxNorm or openFDA) would catch this kind.
6. `agreement.py` counts J1 again for each round-2 file (n = 31 instead of 30). Harmless here; J1 κ
   above uses round 1.

## Reproduce

```bash
python3 scripts/fetch_results.py pilot/pilot_ids.txt --allow-population
python3 scripts/extract.py data/raw pilot/pilot_ids.txt pilot/extracts
python3 scripts/leak_check.py data/raw pilot/extracts pilot/leak_check.json
python3 scripts/sample_handcheck.py
python3 scripts/j1_strings.py build pilot/classifier_sample.csv pilot/j1/input 2
# agents A and B: pilot/tasks/*.md -> pilot/judgments/{A,B}/, pilot/j1/{A,B}/
python3 scripts/verify.py data/raw pilot/extracts pilot/judgments/A
python3 scripts/verify.py data/raw pilot/extracts pilot/judgments/B
python3 scripts/agreement.py pilot/judgments/A pilot/judgments/B pilot/agreement.json
python3 scripts/adjudication.py tasks data/raw pilot/extracts pilot/judgments/A pilot/judgments/B pilot/agreement.json pilot/adjudication.json
# adjudicator -> pilot/judgments/ADJ/
python3 scripts/finalize.py pilot/judgments/A pilot/judgments/ADJ pilot/adjudication.json pilot/judgments/final
python3 scripts/extract.py data/raw pilot/pilot_ids.txt pilot/extracts --round 2 --prior pilot/judgments/final
# round 2 for 1 file: A, B, verify, agreement, adjudication as above; then finalize again into a clean folder
python3 scripts/verify.py data/raw pilot/extracts pilot/judgments/final
python3 scripts/extract.py data/raw pilot/pilot_ids.txt pilot/extracts --round 3 --prior pilot/judgments/final
python3 scripts/rule.py data/raw pilot/judgments/final pilot/results
python3 scripts/pilot_summary.py data/raw pilot/judgments/final pilot/results pilot/pilot_sample.csv pilot/summary.json
python3 scripts/j1_strings.py agree pilot/j1/input pilot/j1/A pilot/j1/B pilot/j1/agreement.json
python3 scripts/j1_strings.py adjtask pilot/j1/input pilot/j1/A pilot/j1/B pilot/j1/agreement.json pilot/j1/adjudication_input.txt
# adjudicator -> pilot/j1/ADJ/
python3 scripts/j1_strings.py final pilot/classifier_sample.csv pilot/j1/input pilot/j1/A pilot/j1/B pilot/j1/ADJ pilot/j1/agreement.json pilot/j1/final.json
python3 scripts/cost_projection.py pilot/cost_log.csv pilot/j1/final.json 30 200 pilot/cost_projection.json
```

`pilot/agreement_round1.json` and `pilot/adjudication_round1.json` keep the round-1 state;
`pilot/agreement.json` and `pilot/adjudication.json` cover both rounds.
