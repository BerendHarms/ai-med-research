# Phase 1a dry run — report (2026-10-17)

**Bottom line:** the pipeline runs end to end on 40 COMPLETED randomized phase 2/3 trials (outside the
study population, so no blinding breach). The dry run found one real validity problem (designs with one
placebo group per dose cohort), which is now fixed and logged as amendment v1.1 (h). Two decisions remain
for Beer before the pilot; Beer decided both on 2026-10-17 (see "Decisions").

## What ran

`fetch_results.py` → `extract.py` (masked, outcome-blind) → agents A and B (independent, Sonnet
subagents, prompt `prompts/agent_judgment.md`) → `verify.py` → `agreement.py` → adjudicator (one trial)
→ `finalize.py` → `rule.py` → `dryrun_report.py`. Round 2 ran for the two trials that needed it.

## Results

| Check | Result |
|---|---|
| Unit tests | 87 pass (`python3 -m unittest discover -s tests`), including J7/S8 tests added after the dry run |
| Deliberate bugs planted to test the tests | 29 of 29 caught in the end (stats, rule, masking, verifier, pooling, J7/S8). One ("ratio null = 0") survived at first; a test was added. |
| Blinding guard | `fetch_results.py` refuses in-population IDs (tested on pilot trial NCT02927366) |
| Agent output verification, first pass | 84 of 84 files pass; 572 cited quotes all found in the extracts |
| Verifier sanity check | a deliberately broken copy (bad quote, unknown group) is rejected |
| Agreement A vs B (66 outcome judgments) | J2, J3, J5, J6: κ = 1.00. J4: agreement 0.98, κ = 0.97 (one disagreement, adjudicated) |
| J1 (stop reason) | not testable here: completed trials have no stop reason. The pilot's 200-string classifier sample covers it. |
| Level B vs the sponsors' own posted analyses | 10 of 10 comparisons give the same significance call; p-values are close (posted 0.881 vs our 0.882; 0.112 vs 0.114; 0.277 vs 0.276) |

**Categories (40 trials):** POSITIVE 9, NEGATIVE 23, HARMFUL 1, NOT_ASSESSABLE 7
(UNSUPPORTED_PARAM 3, NO_CONTROL 3, NO_DENOMINATOR 1). Assessable: 33 of 40 (83%).
Strict first-listed outcome (sensitivity S4): POSITIVE 8, NEGATIVE 21, HARMFUL 1, NOT_ASSESSABLE 10.
Tests used for the chosen outcome: Level A 11 trials, Level B 22 trials.

These are completed trials, so the POSITIVE share here says nothing about the study question.

## Problems found and fixed

| Problem | Fix |
|---|---|
| **Validity:** NCT00942305 has 5 dose cohorts, each with its own placebo group. With one control, every cohort was compared with cohort 1's placebo only, and the trial came out NEGATIVE. | J2 can now name pooled control groups (schema v1.2, amendment v1.1 h). With pooled placebo the 100 mg twice-weekly cohort is POSITIVE: 5 of 50 events vs 22 of 59, p = 0.0015 (threshold 0.01). As I recall, the published primary result is the same (≈10% vs 37%) — recalled, not checked this session. |
| Names inside list fields (`interventionNames`) were not masked. | Lists are masked element by element. |
| A dose written right after a name ("Erlotinib150") and a missing space ("OptifreeReplenish") escaped masking. | Letters-only word edges; spaces and hyphens inside names are optional. |
| One trial lists 33 primary outcomes (84k-character extract). | Agents judge only the first 3 data-eligible primary outcomes; a further round if needed (amendment v1.1 e). Largest extract now 20k characters. |
| Two trials needed a second round (all judged outcomes had no control). | Round-2 extracts (`<NCT>.r2.txt`), merge in `finalize.py`, verification across all rounds. |
| Default-superiority outcomes have no text to cite for J3. | J3 evidence may be null for SUPERIORITY only. |
| "Last class" as the default was arbitrary for sub-measures (HPV types, adverse-event types). | Default is the first class (amendment v1.1 f). |
| Bonferroni *m* could undercount when a 95% interval cannot test at 0.05/m. | *m* is recomputed until stable. |

The dry-run extracts kept the masking the agents actually saw; `verify.py` checks quotes against the
extract file each agent read. The re-judged trial (NCT00942305) and the round-2 extracts use the fixed masking.

## Known limits (not fixed)

- **Alias leaks:** 3 of 40 extracts still show a name for the tested drug that the registry does not list:
  "AMG 888" (NCT01211483), "leptin" (registered as "r-metHuLeptin", NCT00140231), "OT" for oxytocin
  (NCT01568528). Only a drug-synonym dictionary (for example RxNorm) would catch these. Two more extracts
  name background drugs, not the tested one.
- **Crossover and dose-only designs** come out NO_CONTROL. This is by design (the rule compares a tested
  arm with a control arm), but these trials leave the denominator.
- **Source data errors** cannot be detected: in NCT01908205 the group descriptions contradict the group
  titles. Both agents followed the titles.

## Decisions (made by Beer on 2026-10-17, logged as pre-registration amendment v1.2)

1. **Use two different models for agents A and B.** Here both were Sonnet with the same prompt, so their
   errors can be shared and κ overstates reliability. Example: before the fix, both picked cohort 1's
   placebo in NCT00942305. **Decided:** A = Sonnet, B = Opus, adjudicator = Opus (amendment l).
2. **Non-efficacy primary outcomes.** Some trials list feasibility, safety or pharmacokinetic outcomes
   first. The agents set a direction "by convention" for feasibility measures (retention, enrollment
   fractions). A significant result there would count as POSITIVE but is not evidence that the drug works.
   Recommendation: add judgment J7 (outcome type: efficacy / safety / pharmacokinetic / feasibility / other)
   and a pre-specified sensitivity analysis S8 restricted to efficacy outcomes. **Decided:** J7 and S8
   added (amendments i, j); the shortlist now uses the S8 result (amendment k). Agent schema 1.3.
   The dry-run judgments above predate J7 (schema 1.2), so they carry no S8 result. A separate
   J7-only dry run on the same 40 trials (2026-10-18, Sonnet vs Opus) gave κ = 0.898: see
   [j7/REPORT.md](j7/REPORT.md).

## Cost data for the pilot budget

| Run | Subagent tokens | Per trial |
|---|---|---|
| 4 agents × 20 trials (round 1) | 780,241 | ≈ 9,800 per agent per trial |
| 2 agents × 3 files (re-judge + round 2) | 175,227 | ≈ 29,000 per agent per file (fixed prompt cost dominates small batches) |
| Adjudicator, 1 trial (default model) | 102,776 | — |

So batches of about 20 trials are efficient. The pilot (30 trials × 2 agents, plus 200 stop-reason strings)
should need roughly 0.6–0.8 million subagent tokens. The dollar cost depends on the model price, which
this report does not check; the pilot measures it directly from the credit balance.

## Reproduce

```bash
python3 scripts/fetch_results.py dryrun/dryrun_ids.txt
python3 -m unittest discover -s tests
python3 scripts/verify.py data/raw dryrun/extracts dryrun/judgments/A
python3 scripts/verify.py data/raw dryrun/extracts dryrun/judgments/B
python3 scripts/agreement.py dryrun/judgments/A dryrun/judgments/B dryrun/agreement.json
python3 scripts/finalize.py dryrun/judgments/A dryrun/judgments/ADJ dryrun/agreement.json dryrun/judgments/final
python3 scripts/verify.py data/raw dryrun/extracts dryrun/judgments/final
python3 scripts/rule.py data/raw dryrun/judgments/final dryrun/results
python3 scripts/dryrun_report.py data/raw dryrun/judgments/final dryrun/results dryrun/report.json
```

(Do not re-run `extract.py` over `dryrun/extracts` for round 1: that would replace the files the agents
read. Superseded files for NCT00942305 are in `dryrun/*/superseded/`.)

## Per-trial results

| Category | Trials |
|---|---|
| POSITIVE | NCT00942305, NCT01068600, NCT01144377, NCT01211483, NCT01577537, NCT02646566, NCT02691494, NCT03434275, NCT05608005 |
| NEGATIVE | NCT00004054, NCT00140231, NCT00321919, NCT00354341, NCT00456300, NCT00935883, NCT01568528, NCT01729819, NCT01793051, NCT01867294, NCT01891331, NCT01908205, NCT02082912, NCT02165202, NCT02293837, NCT02318134, NCT02468700, NCT02647866, NCT03625466, NCT03834519, NCT04313244, NCT04737265, NCT05233566 |
| HARMFUL | NCT02633956 (LDL concentration rose against placebo) |
| NOT_ASSESSABLE | NCT00003222, NCT00176202, NCT00520351, NCT02561702, NCT03470441, NCT03631407, NCT05350371 |

Full detail per trial: `dryrun/results/<NCT>.json`.
