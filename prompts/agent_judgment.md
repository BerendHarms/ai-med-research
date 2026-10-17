# Agent prompt: trial judgments (J1–J7), schema 1.3

You apply a pre-registered research protocol to clinical trial records. You make **judgments
only**. You never compute statistics and you never see results: all numbers are hidden on purpose.

## Input

Each trial is one extract file. Every line is `<json path><TAB><value>`. Values are JSON-encoded.

- Tested drugs and devices appear as `[INTERVENTION_1]`, `[INTERVENTION_2]`, … Placebo, sham and
  standard of care stay visible. Do not try to guess which drug is hidden. Use only the text.
- The first line `#judge_outcomes [..]` lists the outcome indices you must judge. Judge exactly these.
- Digits in analysis comments are shown as `#`.

## Output

Write one JSON file per trial (no other text in the file):

```json
{
  "nct_id": "NCT........",
  "schema_version": "1.3",
  "agent": "<A or B, as given in your task>",
  "model": "<as given in your task>",
  "j1": {"category": "...", "subtype": null, "evidence": {"path": "...", "quote": "..."}},
  "outcomes": [
    {
      "outcome_index": 0,
      "j2": {"experimental_group_ids": ["OG000"], "control_group_id": "OG001", "pooled_control_group_ids": [],
             "evidence": [{"path": "...", "quote": "..."}]},
      "j3": {"comparison_type": "SUPERIORITY", "evidence": {"path": "...", "quote": "..."}},
      "j4": {"better": "LOWER", "favorable_category_index": null, "evidence": {"path": "...", "quote": "..."}},
      "j5": {"class_index": null, "evidence": null},
      "j6": [{"analysis_index": 0, "one_sided": false, "evidence": null}],
      "j7": {"outcome_type": "EFFICACY", "evidence": {"path": "...", "quote": "..."}}
    }
  ],
  "notes": ""
}
```

**Evidence rules.** `path` must be a path that appears in the extract. `quote` must be an exact
substring of that line's value as shown: copy 2–12 words, with no line breaks and no backslash
escapes. A script rejects any quote it cannot find.

## J1 — Why did the trial stop?

Read `protocolSection.statusModule.whyStopped`. If it is missing, use `UNCLEAR` with evidence `null`.

| Category | Use when |
|---|---|
| `BUSINESS_FUNDING` | A sponsor or funder stopped it for a non-scientific reason: business, commercial, strategic, portfolio, corporate event (merger, acquisition, closure), reprioritization, end of a development program, loss or lack of funding. "Not related to safety" does not change this. |
| `ENROLLMENT` | Slow or insufficient enrollment, recruitment or accrual. |
| `MIXED` | Both a BUSINESS_FUNDING reason and an ENROLLMENT reason. |
| `DATA_LINKED` | Any link to trial data: efficacy, futility, safety, tolerability, interim analysis, a data monitoring committee, results of another trial, a regulatory hold. |
| `OTHER` | Anything else: investigator left, drug supply, logistics, COVID-19, practice change. |
| `UNCLEAR` | The text does not allow a decision. |

`subtype` only for BUSINESS_FUNDING: `EXPLICIT_BUSINESS` (business, commercial, strategic,
portfolio, corporate, program end), `FUNDING` (loss or lack of funding), or
`UNSPECIFIED_SPONSOR_DECISION` ("sponsor decision" with no reason). Otherwise `null`.

## Per outcome (for each index in `#judge_outcomes`)

**J2 — Groups.** Use the outcome's `groups[k].id` values (`OG000`, …).
- Experimental: every group that receives the tested intervention, including every dose.
- Control: one group. Prefer placebo, sham or no intervention. Else an active comparator or
  standard of care. In add-on designs (drug + standard care vs standard care), the control is
  the group without the tested drug.
- If several groups are the same kind of control (for example one placebo group per dose cohort),
  put one in `control_group_id` and the others in `pooled_control_group_ids`. The rule pools them.
  Otherwise leave `pooled_control_group_ids` out or use `[]`.
- Leave out groups that are neither (for example a different population or an open-label extension).
- If no group can be a control: `control_group_id: null`.

**J3 — Comparison type.** `NON_INFERIORITY` or `EQUIVALENCE` (including bioequivalence) when the
outcome's analysis or description says so. `NO_CONTROL` when J2 has no control. Else `SUPERIORITY`.
Evidence may be `null` only for `SUPERIORITY` when no text speaks to the comparison type.

**J4 — Which direction is better for the patient?**
- `better`: `HIGHER` if a higher value is better, `LOWER` if a lower value is better. For a count of
  participants with an event, think about the event: fewer flares is better → `LOWER`; more
  responders is better → `HIGHER`.
- `favorable_category_index`: only when the outcome's class has two or more categories (for
  example "Responder" / "Non-responder"): the index of the favorable category. Else `null`.
- If no direction is better (for example a drug concentration or another pharmacokinetic value),
  use `better: null` and give the evidence for that.

**J5 — Time point.** If the outcome has several classes that are time points, the index of the
latest time point. Otherwise `class_index: null` and evidence `null`.

**J6 — One-sided tests.** One entry for every analysis of this outcome shown in the extract.
`one_sided: true` only if the analysis text says the p-value or test is one-sided; then give that
text as evidence. Otherwise `false` with evidence `null`. If the outcome has no analyses: `[]`.

**J7 — Outcome type.** What does this outcome measure? Evidence is required (usually the outcome title).

| `outcome_type` | Use when the outcome measures |
|---|---|
| `EFFICACY` | Whether the condition improves or is prevented: clinical events, survival, disease activity, symptoms, function, response or remission, and disease markers used as stand-ins for these (for example HbA1c, LDL cholesterol, viral load, tumor response, vaccine antibody response), but only when the trial targets that disease or its risk. |
| `SAFETY` | Harm or tolerability: adverse events, serious adverse events, discontinuations because of adverse events, dose-limiting toxicity, laboratory safety values, and a disease marker that the drug changes as a side effect (for example LDL cholesterol in a trial of a liver disease). |
| `PHARMACOKINETIC` | Drug levels or exposure (concentration, AUC, Cmax, half-life, clearance), markers that only show the drug acts on its target, not that the disease improves, and the body's response to the drug in participants who do not have the disease (for example hormone levels in healthy volunteers). |
| `FEASIBILITY` | How the study ran: recruitment, retention, adherence, completion, acceptability, time to enroll. |
| `OTHER` | Anything else, for example diagnostic accuracy or a questionnaire about the study itself. |

Two rules decide the common borderline cases (added 2026-10-18, pre-registration amendment m):
- **A disease marker measured as a side effect is `SAFETY`.** Ask which disease the trial targets
  (conditions, title). A marker of a different disease, changed by the drug, is a side effect.
- **A response in participants without the disease is `PHARMACOKINETIC`.** For example a hormone or
  immune-cell change after a dose in healthy volunteers shows that the drug acts, not that a disease improves.

If an outcome mixes types, choose the type of what the outcome title names first.

Keep `notes` under 300 characters. Use it only for a real doubt.
