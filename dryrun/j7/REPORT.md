# J7 dry run — report (2026-10-18)

**Bottom line:** J7 (outcome type) passes the pilot's go criterion with a wide margin. Agent A
(Sonnet) and agent B (Opus) agree on 63 of 66 outcomes: Cohen's κ = 0.898 (criterion: ≥ 0.6).

## Setup

- Same 40 extract files as the phase 1a dry run (38 round-1 files with outcomes to judge, plus 2
  round-2 files): 66 outcomes. Completed trials outside the study population.
- Task prompt: `prompts/j7_only.md`, which applies the J7 section of `prompts/agent_judgment.md`.
- Agent A: Sonnet, 2 batches of 20. Agent B: Opus, 2 batches of 20. Independent; neither saw the
  other's files. A transcript audit found no access to `data/raw/`, results, judgments, or the other
  agent's folder.
- Checker: `scripts/j7_dryrun.py` (verification, κ, confusion table, S8 preview).

## Results

| Measure | Value |
|---|---|
| κ, first pass as written by the agents | 0.828 (agreement 0.922, 64 outcomes compared) |
| Verification, first pass | 78 of 80 files pass. The 2 failures are a filing error (see below) |
| **κ, filing error corrected** | **0.898** (agreement 0.955, 66 outcomes) |
| κ, EFFICACY vs not EFFICACY (what S8 uses) | 0.888 |

Confusion table (A / B), filing error corrected: EFFICACY/EFFICACY 46, SAFETY/SAFETY 12,
FEASIBILITY/FEASIBILITY 5, PHARMACOKINETIC/EFFICACY 3.

**The filing error.** Agent A (Sonnet, batch 2) saved its NCT05350371 judgment as NCT05608005.json and
the reverse, with matching wrong `nct_id` labels. Each file passes the verifier against the *other*
trial's extract, so the judgments themselves were right. The verifier caught it at once (wrong outcome
indices, quotes not found). For κ on the content, `dryrun/j7/A_swapfix/` holds a copy with the two
files swapped back. The agent's original files are unchanged in `dryrun/j7/A/`. In the pipeline,
such a file goes back for re-judgment or to the adjudicator, as any verification failure does.

**The only real disagreement:** NCT00140231, all 3 outcomes (cortisol, ACTH, CD3 count). This is a
fasting physiology study in healthy volunteers. A said PHARMACOKINETIC (a marker of drug action),
B said EFFICACY. Both flagged it as a doubt. The J7 definition does not cover healthy-volunteer
mechanism studies.

## What J7 changes (S8 preview on the agreed labels)

| Result | Main rule | S8 (efficacy only) |
|---|---|---|
| POSITIVE | 9 | 9 |
| NEGATIVE | 23 | 19 |
| HARMFUL | 1 | 0 |
| NOT_ASSESSABLE | 7 | 11 (NO_EFFICACY_OUTCOME 5, NO_ASSESSABLE_EFFICACY_OUTCOME 4, UNSUPPORTED_PARAM 2) |
| J7 disagreed (excluded) | — | 1 |

Of the 32 trials with a main-rule result and agreed labels, **6 (19%) rest on a non-efficacy outcome**:
3 NEGATIVE on safety, 2 NEGATIVE on feasibility, and the 1 HARMFUL (NCT02633956: LDL rose, which both
agents typed as SAFETY). All 9 POSITIVE results are on efficacy outcomes. So in this sample, J7 does
not remove any positive signal, but without J7 about one result in five would not be about efficacy.

## Two wording gaps in the J7 definition (recommended fix before the pilot)

1. **A disease marker measured as a side effect.** The definition lists LDL cholesterol under EFFICACY.
   In NCT02633956 the condition is a liver disease and LDL is the drug's lipid side effect. Both agents
   independently chose SAFETY, which fits the trial. Proposed wording: a disease marker counts as
   EFFICACY only when the trial targets that disease or its risk; the same marker measured as a side
   effect is SAFETY.
2. **Healthy-volunteer mechanism studies** (NCT00140231). Proposed wording: in participants without
   the disease, a body response to the drug is PHARMACOKINETIC (drug action), not EFFICACY.

**Applied 2026-10-18** as pre-registration amendment (m), version 1.3, in the J7 section of
`prompts/agent_judgment.md`. The κ above was measured with the earlier wording; the pilot measures J7
with the new one. The S8 reason-code fix found during this run is amendment (n).

## Masking

Agent B also noticed visible names. Most are known: "AMG 888", "leptin" and "OT" (alias leaks), and
"Erlotinib150" and "OptifreeReplenish" (in the original dry-run extracts; fixed in the code since).
New: "Serum valproate" in NCT00176202, a word form of the registered "valproic acid" and "divalproex".
So 4 of 40 extracts have an alias leak of a tested drug.

## Cost

| Agent | Subagent tokens (40 files) | Per file |
|---|---|---|
| A, Sonnet | 324,450 | ≈ 8,100 |
| B, Opus | 328,625 | ≈ 8,200 |

Token use is about the same for both models. Their price per token differs; this report does not
check prices.
