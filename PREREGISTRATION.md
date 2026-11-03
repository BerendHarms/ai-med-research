# Pre-registration: do "business reason" trial stops hide working drugs?

- **Version:** 1.0, frozen 2026-10-17 by the git commit that adds this file. The commit hash and
  timestamp are the freeze record. Any later change goes in the changelog (section 13).
  Current version: **1.4** (v1.1: implementation clarifications; v1.2: outcome type J7, sensitivity
  analysis S8, shortlist on efficacy outcomes, agent models; v1.3: two J7 definition rules; all before
  the pilot. v1.4, after the pilot and before the main run: randomized trials only, budget, frozen
  prompts; see section 13).
- **Authors:** Beer Harms, with Claude (Anthropic) as research assistant.
- **Status at freeze:** no results section of any trial in the study population has been read.

## 0. Blinding statement

Before this freeze, the authors saw only:

1. Registry metadata of the population (titles, conditions, interventions, sponsors, design,
   stop reasons). The snapshot script fetches no results fields, and it asserts this.
2. About 60 stop-reason strings, to tune the keyword strata (section 3.2), plus the 30 pilot rows.
3. The results-section *structure* of 40 COMPLETED randomized phase 2/3 trials. These trials are
   outside the population. We used them only to learn the data format.
4. Aggregate registry counts (for example, how many terminated trials post results).

No primary-outcome result of a TERMINATED trial was seen.

## 1. Question

When a sponsor stops a trial for a non-scientific reason (business, strategy, funding), did the
drug show a signal of benefit at the time it stopped? A drug that worked but lost its funding is
the cheapest kind of treatment to bring back, especially for rare diseases.

## 2. Data

- **Source:** ClinicalTrials.gov API v2 (`https://clinicaltrials.gov/api/v2/studies`).
- **Population snapshot:** `data/snapshot/population-2026-10-17.jsonl`, made by `scripts/snapshot.py`.
  - Query: `AREA[HasResults]true AND AREA[Phase](PHASE2 OR PHASE3)`, overall status `TERMINATED`.
  - 7,109 trials. SHA-256 `1779dc1d080b54ce22d95e981679b223735ead6856ce19d85703f4a02becb502`.
  - Phases: PHASE2 4,129; PHASE3 1,625; PHASE1/PHASE2 1,088; PHASE2/PHASE3 267.
- **Results data:** fetched per trial in phase 1 and later, into `data/raw/` (not committed).
  Results posted after the snapshot date are out of scope.

## 3. Groups

### 3.1 Confirmatory stop-reason classification

Two independent LLM agents classify every non-empty `whyStopped` string (6,616 strings; 493 are
empty and excluded). An adjudicator agent settles disagreements. Categories:

| Category | Definition |
|---|---|
| `BUSINESS_FUNDING` | Stopped by a sponsor or funder decision for a non-scientific reason: business, commercial, strategic, portfolio, corporate event (merger, acquisition, closure), reprioritization, end of a development program, loss or lack of funding. Statements such as "not related to safety" do not change the category. |
| `ENROLLMENT` | Stopped because of slow or insufficient enrollment, recruitment or accrual. |
| `MIXED` | Both a `BUSINESS_FUNDING` reason and an `ENROLLMENT` reason are given. |
| `DATA_LINKED` | Any stated link to trial data: efficacy, futility, safety, tolerability, interim analysis, a data monitoring committee, results of another trial, regulatory hold. |
| `OTHER` | Any other reason (investigator left, drug supply, logistics, COVID-19, practice change). |
| `UNCLEAR` | The text does not allow a decision (for example "see detailed description"). |

Subtypes of `BUSINESS_FUNDING`: `EXPLICIT_BUSINESS` (business, commercial, strategic, portfolio,
corporate, program end), `FUNDING` (loss or lack of funding), and `UNSPECIFIED_SPONSOR_DECISION`
("sponsor decision" with no reason).

- **Primary group:** `BUSINESS_FUNDING`.
- **Comparator group:** `ENROLLMENT`. These trials also stopped early, but not by a sponsor's
  choice about the drug. So both groups lose statistical power in a similar way.

### 3.2 Keyword strata (sampling only)

`scripts/strata.py` assigns keyword strata. They define the pilot sampling frame only. They are
never used for confirmatory analysis. Counts in the snapshot: DATA_MENTION 2,140; ENROLLMENT 1,976;
OTHER 1,327; BUSINESS_FUNDING 1,032; MISSING 493; MIXED 141.

## 4. Script prefilter (no LLM)

- A trial with exactly one registry arm group is `NOT_ASSESSABLE` (`SINGLE_ARM`).
- A trial with no posted primary outcome measure is `NOT_ASSESSABLE` (`NO_RESULTS_DATA`).
- All other trials go to the agents.

## 5. What the agents judge, and what the scripts compute

The agents make **judgments only**. Scripts do **all arithmetic and all tests**.

Agents see a compact extract that a script builds from the results JSON. In the extract, the
registry intervention names are replaced by `[INTERVENTION_k]`, except placebo and sham. This
masking reduces the chance that an agent uses what it already knows about a drug's later fate.

| ID | Judgment |
|---|---|
| J1 | Stop-reason category and subtype (section 3.1) |
| J2 | Group mapping for the chosen outcome: which result groups are experimental, which one is the control (placebo, sham or no intervention first; else active comparator or standard of care) |
| J3 | Comparison type: superiority, non-inferiority, equivalence, or no control |
| J4 | Favorable direction: is a higher or a lower value better? For count outcomes: which category is the favorable one? |
| J5 | Time point, when an outcome lists several: the latest time point listed |
| J6 | One-sided flag: does the posted analysis say the p-value is one-sided? |
| J7 | *(added in v1.2, amendment i)* Outcome type: efficacy, safety, pharmacokinetic, feasibility or other |

Each judgment cites a JSON field path and a short quote. A script checks that the path exists and
that the quote is an exact substring of that field. Two agents work independently. An adjudicator
settles each disagreement. If the adjudicator cannot decide, the trial is `NOT_ASSESSABLE`
(`AGENT_DISAGREEMENT_UNRESOLVED`).

## 6. Outcome selection

- **Main rule:** the first PRIMARY outcome measure, in posted order, that gives an assessable
  experimental-versus-control comparison. The script records which outcome it used.
- **Sensitivity:** strictly the first-listed primary outcome.

## 7. Positive-signal rule

Significance level: alpha = 0.05 two-sided, divided by *m*, the number of experimental-versus-control
comparisons for the chosen outcome (Bonferroni). A posted analysis that pools several experimental
groups against the control counts as one comparison.

### 7.1 Level A: a posted analysis exists

Use the first posted analysis (in posted order) that includes the control group and at least one
experimental group.

- **Comparison type:** `SUPERIORITY`, `SUPERIORITY_OR_OTHER` and `SUPERIORITY_OR_OTHER_LEGACY` are
  superiority. `NON_INFERIORITY*` and `EQUIVALENCE*` go to the non-inferiority stratum (section 7.4).
  `OTHER` counts as superiority, unless J3 finds that the analysis describes non-inferiority or equivalence.
- **p-value parsing:** remove spaces. A plain number is used as is. An upper bound such as `<0.001`
  or `<=0.01` is significant only if the bound is at or below the threshold. A lower bound such as
  `>0.05` is not significant. If J6 says one-sided: two-sided p = min(1, 2p).
- **No p-value, but a confidence interval:** use it if `ciPctValue` >= 100 x (1 - 0.05/m) and the
  interval is two-sided. Significant if it excludes the null value. The null is 1 when `paramType`
  contains "ratio" (hazard, odds, risk, rate, geometric mean ratio), else 0.
- **p-value and interval disagree:** the p-value wins.
- **Direction:** from the effect estimate and J4. If there is no estimate, from the group values and J4.
  No usable direction gives `DIRECTION_UNCLEAR`.

### 7.2 Level B: no posted analysis

The script computes a test from the group-level data:

| `paramType` | Data needed | Test |
|---|---|---|
| `COUNT_OF_PARTICIPANTS` | counts + denominators | Fisher exact, two-sided |
| `NUMBER` | unit is a percentage of participants, + denominators | counts = round(% x n / 100), then Fisher exact |
| `MEAN` | SD, SE (SD = SE x sqrt(n)) or group 95% CI (SE = width / 3.92), + n | Welch t-test |
| `LEAST_SQUARES_MEAN` | SE or group 95% CI | z-test on the difference |
| `GEOMETRIC_MEAN` | group 95% CI (log-scale SE = (ln U - ln L) / 3.92) or geometric CV, + n | z-test on the log difference |
| `MEDIAN`, time-to-event, any other | none | `NOT_ASSESSABLE` (`UNSUPPORTED_PARAM`) |

Missing denominators give `NO_DENOMINATOR`. Missing dispersion gives `NO_DISPERSION`.
Known limit: least-squares means from one model are correlated, so the z-test is approximate.

### 7.3 Categories

| Category | Rule |
|---|---|
| `POSITIVE` | At least one comparison is significant in the favorable direction, and none in the unfavorable direction |
| `HARMFUL` | At least one comparison is significant in the unfavorable direction, and none in the favorable direction |
| `CONFLICTING` | Significant comparisons in both directions |
| `NEGATIVE` | Assessable, and no comparison is significant |
| `NOT_ASSESSABLE` | With one reason code: `SINGLE_ARM`, `NO_CONTROL`, `NO_RESULTS_DATA`, `UNSUPPORTED_PARAM`, `NO_DENOMINATOR`, `NO_DISPERSION`, `DIRECTION_UNCLEAR`, `AGENT_DISAGREEMENT_UNRESOLVED` |

"Assessable" means `POSITIVE`, `HARMFUL`, `CONFLICTING` or `NEGATIVE`.

### 7.4 Non-inferiority and equivalence

These trials are not in the headline numbers. We report their count and how many met the
non-inferiority test as posted.

## 8. Hypotheses and analysis

- **H1 (descriptive, primary):** the share of `POSITIVE` among assessable primary-group trials,
  with a Wilson 95% CI. We also report the share among all primary-group trials, with
  `NOT_ASSESSABLE` in the denominator.
- **H2 (comparative, primary):** the `POSITIVE` share in the primary group minus the share in the
  comparator group, among assessable trials. Two-sided Fisher exact test; Newcombe hybrid-score 95% CI
  for the risk difference.
  - Difference > 0 with p < 0.05: support for **"hidden cures"** (business stops hide working drugs).
  - Difference < 0 with p < 0.05: support for **"euphemism"** ("business reasons" often hide failure).
  - Otherwise: no evidence of a difference. We report the CI.
- **Secondary (adjusted H2):** logistic regression of `POSITIVE` on group, phase (contains PHASE3
  versus not), sponsor class (INDUSTRY versus other) and log actual enrollment.
- **Pre-specified sensitivity analyses:**
  - S1: INDUSTRY sponsors only.
  - S2: `EXPLICIT_BUSINESS` subtype only (no `FUNDING`, no `UNSPECIFIED_SPONSOR_DECISION`).
  - S3: Level A comparisons only.
  - S4: strict first-listed primary outcome (section 6).
  - S5: `MIXED` trials added to the primary group.
  - S6: randomized trials only.
  - S7: with and without the pilot trials.
  - S8 *(added in v1.2, amendment j)*: efficacy outcomes only. Per trial, the first PRIMARY outcome,
    in posted order, that J7 calls `EFFICACY` and that gives an assessable comparison. H1 and H2 are
    recomputed on this result. Trials without one are `NOT_ASSESSABLE` (`NO_EFFICACY_OUTCOME`, or
    `NO_ASSESSABLE_EFFICACY_OUTCOME` when efficacy outcomes exist but none can be tested).

## 9. Shortlist rule ("shelved with a signal")

A primary-group trial that is `POSITIVE` under S8 (an efficacy outcome; amendment k in v1.2) enters
the shortlist when both conditions are true at the snapshot date:

1. The experimental drug is not approved for that condition (checked against Drugs@FDA / openFDA
   labels and EMA records; the agent cites the source).
2. No later ClinicalTrials.gov study of the same drug in the same condition has the status
   recruiting, active, enrolling by invitation, not yet recruiting, or completed.

Each shortlisted drug gets a one-page brief. The briefs are research hypotheses for researchers and
patient foundations. They are never treatment advice.

## 10. Sample size and power

The analysis uses all eligible trials, so these figures show precision, not a target. From
`scripts/power.py` (normal approximation, Monte Carlo check: analytic power 0.800, simulated 0.808).

**H2 minimum detectable difference** (percentage points; alpha 0.05 two-sided; power 0.80; equal n):

| Comparator rate | n=100/group | n=200/group | n=300/group | n=400/group | n=600/group |
|---|---|---|---|---|---|
| 10% | +15.0 | +10.0 | +7.9 | +6.7 | +5.4 |
| 20% | +17.9 | +12.3 | +9.9 | +8.5 | +6.8 |
| 30% | +19.3 | +13.5 | +10.9 | +9.4 | +7.6 |
| 40% | +19.7 | +13.9 | +11.4 | +9.8 | +8.0 |

**H1 Wilson 95% CI half-width** (percentage points):

| Observed rate | n=100 | n=200 | n=300 | n=400 | n=600 |
|---|---|---|---|---|---|
| 10% | ±6.0 | ±4.2 | ±3.4 | ±3.0 | ±2.4 |
| 20% | ±7.8 | ±5.5 | ±4.5 | ±3.9 | ±3.2 |
| 30% | ±8.8 | ±6.3 | ±5.2 | ±4.5 | ±3.7 |
| 40% | ±9.4 | ±6.7 | ±5.5 | ±4.8 | ±3.9 |

Expected size (an estimate, not a fact): the pure keyword business stratum has 725 trials with two
or more arm groups, and 483 with a comparator-type arm. The pilot measures the real assessable share.

## 11. Comparator sampling and budget fallback

- The comparator is a seeded random sample of `ENROLLMENT` trials, the same size as the primary group.
- If the pilot shows that the full run costs more than the remaining budget, both groups get a
  seeded random subsample of equal size *n*, with n = floor(budget / (2 x cost per trial)).
- Seeds for the main run: 20261019 (comparator sample), 20261020 (budget subsample).

## 12. Models and prompts

The run log records the model names, prompts and token use. Prompts are frozen after the pilot.
*(v1.2, amendment l)* Agent A: Sonnet (`claude-sonnet-5-5`). Agent B: Opus (`claude-opus-5-5`).
Adjudicator: Opus. Using two different models makes their errors less likely to be shared.

## 13. Amendments

Every change after the freeze gets a dated entry below, with the reason. If the positive-signal
rule (section 7) changes after the pilot, the 30 pilot trials are excluded from the confirmatory
analysis.

| Date | Change | Reason |
|---|---|---|
| 2026-10-17 | Version 1.0 frozen | — |
| 2026-10-17 | **v1.1, before the pilot.** (a) Direction (7.1) comes from the group-level values and J4, not from the posted effect estimate. No usable group values: `DIRECTION_UNCLEAR`. | The registry has no structured field for the sign of an estimate (experimental minus control, or the reverse). |
| 2026-10-17 | v1.1 (b) A posted analysis with neither a parseable p-value nor an interval at the needed level is not used. That comparison goes to Level B. | Section 7.1 did not cover this case. |
| 2026-10-17 | v1.1 (c) A confidence interval without `ciNumSides` = `TWO_SIDED` is not used. | Makes "the interval is two-sided" testable. |
| 2026-10-17 | v1.1 (d) The extract is outcome-blind: measurement values, spreads, limits, denominators, p-values, estimates and interval limits are hidden; digits in analysis comments become `#`. Quotes are checked against the value as the agent saw it. | Stops agent judgments (J2–J6) from depending on which arm did better. |
| 2026-10-17 | v1.1 (e) Agents judge per primary outcome: the first 3 primary outcomes, in posted order, whose data could support a test; a further round if none ends up assessable. The data check uses only which fields are present, never their values. | Needed to apply section 6 without judging every outcome (one trial lists 33). |
| 2026-10-17 | v1.1 (f) When J5 gives no class, the rule uses the first class in posted order. | Several outcomes list sub-measures, not time points; "first" matches section 6. |
| 2026-10-17 | v1.1 (g) New reason code `DATA_INCONSISTENT`: counts above their denominator, non-positive geometric means or limits, or a zero standard error. | Section 7.3 had no code for broken data. |
| 2026-10-17 | v1.1 (h) J2 may name several control groups of the same kind (for example one placebo group per dose cohort). The rule pools them: counts and denominators are summed; means use the combined mean and SD; least-squares and geometric means use inverse-variance pooling. A posted analysis counts if it includes at least one of the control groups. | The dry run found a 5-cohort trial with one placebo group per cohort (NCT00942305). With one control only, every cohort was compared with cohort 1's placebo, which is not how the design works. |
| 2026-10-17 | **v1.2, before the pilot.** (i) New judgment J7, per outcome: outcome type `EFFICACY`, `SAFETY`, `PHARMACOKINETIC`, `FEASIBILITY` or `OTHER` (definitions in `prompts/agent_judgment.md`). Dual agents, verified evidence, kappa >= 0.6 in the pilot like J1–J6. Agent output schema 1.3. | The dry run showed primary outcomes that are feasibility measures (retention, enrollment fractions). The agents gave them a direction "by convention". A significant result there would count as `POSITIVE` but is not evidence that a drug works. |
| 2026-10-17 | v1.2 (j) New sensitivity analysis S8: efficacy outcomes only (section 8). Judgment rounds continue until both the main result and the S8 result are settled. | Shows how much the headline depends on non-efficacy outcomes. |
| 2026-10-17 | v1.2 (k) The shortlist (section 9) uses the S8 result: only a `POSITIVE` on an efficacy outcome qualifies. | A shelved drug "with a signal" must have a signal of benefit, not of feasibility or drug exposure. |
| 2026-10-17 | v1.2 (l) Agent models: A = Sonnet, B = Opus, adjudicator = Opus (section 12). | In the dry run both agents were Sonnet with the same prompt, so shared errors were likely (for example, both picked cohort 1's placebo in NCT00942305 before amendment h). |
| 2026-10-18 | **v1.3, before the pilot.** (m) Two rules added to the J7 definition in `prompts/agent_judgment.md`: a disease marker that the drug changes as a side effect is `SAFETY` (EFFICACY only when the trial targets that disease or its risk); the body's response to the drug in participants without the disease (for example healthy volunteers) is `PHARMACOKINETIC`. | The J7-only dry run (`dryrun/j7/REPORT.md`, κ = 0.898) met both cases: LDL in a liver-disease trial (both agents chose SAFETY against the definition's LDL example), and hormone and immune-cell responses in healthy volunteers (the only real disagreement). The κ was measured with the earlier wording; the pilot measures J7 with this one. |
| 2026-10-18 | v1.3 (n) S8 reason code: a trial with no testable primary outcome at all keeps the main data reason (for example `UNSUPPORTED_PARAM`) instead of `NO_EFFICACY_OUTCOME`. | Such outcomes never get a J7 judgment, so "no efficacy outcome" would claim something unknown. Category (`NOT_ASSESSABLE`) is unchanged. |

| 2026-11-03 | **v1.4, after the pilot, before the main run** (decided by Beer, 2026-11-03). (o) The main run goes ahead although two pilot criteria were not met: assessable share 8/30 = 27% (re-plan line 30%) and projected full-run cost ≈ $454 (limit $150). The prompts are frozen as used in the pilot (`prompts/agent_judgment.md` schema 1.3, `prompts/j1_only.md`, `prompts/adjudicator.md`), unchanged. | The credits expire on 2026-11-04 at 9:00. Changing the prompts would require re-running the pilot, which does not fit in time. The decision used only the pilot's assessable share and cost (`pilot/REPORT.md`); nobody looked at the pilot's split into POSITIVE, NEGATIVE, HARMFUL and CONFLICTING. |
| 2026-11-03 | v1.4 (p) **Population: randomized trials only.** The main run covers the snapshot trials with `allocation` = RANDOMIZED, two or more registry arm groups, and a non-empty `whyStopped`: 3,498 trials. J1 (section 3.1) classifies these 3,498 stop reasons. Sensitivity analysis S6 (randomized only) is then the main analysis and is dropped. The positive-signal rule (section 7) is unchanged, so the randomized pilot trials stay in the confirmatory analysis. | In the pilot, 0 of 10 non-randomized trials were assessable (all NO_CONTROL: dose cohorts and single-drug cohorts), against 8 of 20 randomized trials. With a fixed budget, the restriction more than doubles the expected number of assessable trials. |
| 2026-11-03 | v1.4 (q) **Budget fallback (section 11), made precise.** Budget B = $190 of subagent spend at Claude API list prices (`scripts/cost_projection.py`), covering J1 and the trial judgments. After J1: n = floor((B − actual J1 cost) / (2 × $0.173)), where $0.173 is the pilot's cost per trial. Primary group: trials with final J1 = BUSINESS_FUNDING. Comparator: seeded sample (seed 20261019) of trials with final J1 = ENROLLMENT, the same size as the primary group. Then each group gets a seeded random subsample of size n (seed 20261020) if n is smaller. Each frame is sorted by NCT id before sampling (`random.Random(seed).sample`). A sampled pilot trial reuses its pilot final judgment (same prompts and pipeline); its group comes from the main-run J1. | Section 11 did not say whether the J1 classification counts against the budget, and the pilot showed that it is a large part of the cost. |
| 2026-11-03 | v1.4 (r) Shortlist checks (section 9) use openFDA (`api.fda.gov`, drug labels and Drugs@FDA) and the ClinicalTrials.gov API; EMA records where reachable. The check is done for each POSITIVE (S8) primary-group trial after the analysis. | Names the sources, which section 9 left open. |

| 2026-11-03 | v1.4 (s) Sampled trials whose extract lists no outcome to judge (`#judge_outcomes` = [], because no primary outcome has data a test could use) are not sent to the agents: the script screen already fixes their result (NOT_ASSESSABLE with its data reason), and their J1 comes from the string classifier. They are evaluated by `rule.py` with an empty judgment. Logged after the extract step and before any trial judgment. | Agents would judge only J1 for these trials, which is not used; the result cannot change. Saves about 40% of the trial-judgment cost. |

| 2026-11-03 | v1.4 (t) **Sample extended to all eligible trials.** The main-run cost per trial is far below the pilot estimate ($0.173) used in (q): 40% of trials need no agent (s), and batches are larger (spend after 49 of 54 trial batches: $75, J1 included). Section 11 uses all eligible trials when the budget allows, so the sample is extended to the whole primary group (857 trials with final J1 = BUSINESS_FUNDING) and the whole comparator sample of 857 (seed 20261019, as in q). **Main analysis:** the full sample, if all its judgments are complete before the credits expire; otherwise the n = 444 subsample from (q). **New sensitivity analysis S9:** the n = 444 per group subsample (seed 20261020), reported either way. Budget B = $190 is unchanged. | Decided and committed before any trial result was computed: no rule output exists yet for any main-run trial. Larger samples raise power for H2 and the number of shortlist candidates. |

None of these changes was informed by results of an in-population trial. All were made during or
right after the phase 1a dry runs (including the J7-only run) on 40 COMPLETED trials outside the
population, before the pilot.
So per this section the pilot trials stay in the confirmatory analysis. Note on (l): the
adjudicator uses the same model as agent B, which may lean adjudications toward B; the pilot
reports how often the adjudicator sides with each agent.
