# Pre-registration: do "business reason" trial stops hide working drugs?

- **Version:** 1.0, frozen 2026-10-17 by the git commit that adds this file. The commit hash and
  timestamp are the freeze record. Any later change goes in the changelog (section 13).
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

## 9. Shortlist rule ("shelved with a signal")

A primary-group `POSITIVE` trial enters the shortlist when both conditions are true at the snapshot date:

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

## 13. Amendments

Every change after the freeze gets a dated entry below, with the reason. If the positive-signal
rule (section 7) changes after the pilot, the 30 pilot trials are excluded from the confirmatory
analysis.

| Date | Change | Reason |
|---|---|---|
| 2026-10-17 | Version 1.0 frozen | — |
