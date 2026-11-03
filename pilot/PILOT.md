# Pilot design (phase 1)

Status: **steps 1–6 run on 2026-11-03 (branch `pilot-1b`); step 7 (hand check) pending.** Results:
[REPORT.md](REPORT.md). The pilot reads trial results, so it runs only after
PREREGISTRATION.md v1.0 is committed. It runs in a cloud session (Custom network with
`clinicaltrials.gov`), because one goal is to measure the real credit cost.

## Goals

1. Measure the cost per trial, to size the main run.
2. Measure agreement between the two agents on each judgment (J1–J7).
3. Measure how many trials are assessable, and how often Level A and Level B apply.
4. Test the field-path verifier, the intervention-name masking and the rule scripts on real data.
5. Freeze the prompts.

## Samples

Both are drawn by `scripts/sample_pilot.py` from the frozen snapshot. The script checks the snapshot
SHA-256 first.

| File | What | Seed |
|---|---|---|
| `pilot_sample.csv` | 30 trials: 20 from the pure BUSINESS_FUNDING keyword stratum (frame: 725 trials) + 10 from the pure ENROLLMENT stratum (frame: 1,102). Only trials with 2 or more registry arm groups, because single-arm trials never reach the agents. | 20261017 |
| `classifier_sample.csv` | 200 stop-reason strings: 40 from each keyword stratum (BUSINESS_FUNDING, ENROLLMENT, MIXED, DATA_MENTION, OTHER). Tests J1 on hard cases too, for example "business decision, not related to safety", which the trial pilot frame excludes. | 20261018 |

The keyword strata are rough on purpose. Example: NCT01310855 is in the ENROLLMENT stratum, but its
stop reason says the drug maker stopped developing the drug. J1 must catch such cases.

Hand-check subset: 10 of the 30 trials, drawn with seed 20261021 when the pilot starts.

## Steps

0. **Dry run, outside the population — DONE 2026-10-17.** See [../dryrun/REPORT.md](../dryrun/REPORT.md).
   Built the scripts and ran them on 40 COMPLETED randomized phase 2/3 trials. This tested the code
   without unblinding anything. Before the pilot: choose two different models for agents A and B, and
   decide on judgment J7 (outcome type) — both are open decisions in the report.
   - `fetch_results.py`: full records into `data/raw/` (not committed).
   - `extract.py`: compact extract per trial, with intervention names masked.
   - `verify.py`: every cited field path exists and every quote is an exact substring.
   - `rule.py`: Level A / Level B tests and categories (PREREGISTRATION.md section 7), with unit
     tests on hand-made cases (one per row of the Level B table, plus p-value parsing edge cases).
1. Fetch the 30 pilot trials.
2. Agent A (Sonnet) and agent B (Opus) each read every extract on their own. Neither sees the other's
   output. Batches of about 20 trials per agent keep the fixed prompt cost low (dry run: about 9,800
   tokens per agent per trial in batches of 20, about 29,000 in batches of 3).
3. `verify.py` checks both outputs.
4. The adjudicator settles each disagreement.
5. `rule.py` assigns the categories.
6. Run J1 on the 200 classifier strings (agent A, agent B, adjudicator).
7. Hand check: Beer and a local Claude session read the full raw records of the 10 hand-check
   trials and assign a category without the pipeline output. Then we compare.

## Measures and go / no-go criteria

| Measure | Go if |
|---|---|
| Cohen's kappa, agent A (Sonnet) vs agent B (Opus), per judgment J1–J7 (trial pilot; J1 also on the 200 strings) | >= 0.6 for every judgment |
| Adjudicator (Opus) sides with A vs with B | Reported (the adjudicator shares B's model) |
| Share of trials whose main-rule outcome is not EFFICACY (J7); S8 categories | Reported |
| Field-path and quote verification after adjudication | 100% pass |
| Hand check: same final category as the pipeline | >= 9 of 10 |
| Assessable share (POSITIVE + NEGATIVE + HARMFUL + CONFLICTING) | Reported. If below 30%, re-plan: the study is then too small (see the power table) |
| Level A share, Level B share, NOT_ASSESSABLE share by reason code | Reported |
| Masking leaks: extracts that still contain a registry intervention name | Reported, and fixed before the main run |
| Cost per trial: credit balance before and after, plus tokens from the run log | Projected main-run cost <= $150, else use the budget fallback (PREREGISTRATION.md section 11) |

If a criterion fails, we fix the prompts or scripts and run the pilot again on the same 30 trials.
If the positive-signal rule itself changes, we log an amendment, and the pilot trials leave the
confirmatory analysis.

## Agent output schema (v1.3)

One JSON object per agent per trial. The agent prompt is `prompts/agent_judgment.md`;
`scripts/verify.py` enforces this schema.

- v1.1 (2026-10-17): judgments are given **per primary outcome** (`outcomes` list), because the
  rule takes the first assessable primary outcome (PREREGISTRATION.md section 6). The extract's first
  line `#judge_outcomes` lists the outcomes to judge: the first 3 primary outcomes, in posted order,
  whose data could support a test. If none of them ends up assessable, a second round judges the next 3.
- v1.2 (2026-10-17): optional `j2.pooled_control_group_ids` for designs with one control group per
  cohort (found in the dry run: NCT00942305). PREREGISTRATION.md amendment v1.1 (h).
- v1.3 (2026-10-17): required `schema_version: "1.3"` and per-outcome judgment `j7` (outcome type),
  PREREGISTRATION.md amendment v1.2 (i). The phase 1a dry-run files predate J7 and carry no
  `schema_version`; `verify.py` reads them as v1.2.
- `path` must be a line of the extract. `quote` must be an exact substring of the value **as the agent
  saw it**: masked intervention names, and `#` for digits in analysis comments.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "agent_judgment v1.3",
  "type": "object",
  "required": [
    "nct_id",
    "schema_version",
    "agent",
    "model",
    "j1",
    "outcomes"
  ],
  "$defs": {
    "evidence": {
      "type": "object",
      "required": [
        "path",
        "quote"
      ],
      "properties": {
        "path": {
          "type": "string"
        },
        "quote": {
          "type": "string",
          "maxLength": 300
        }
      }
    },
    "outcome": {
      "type": "object",
      "required": [
        "outcome_index",
        "j2",
        "j3",
        "j4",
        "j5",
        "j6",
        "j7"
      ],
      "properties": {
        "outcome_index": {
          "type": "integer",
          "minimum": 0,
          "description": "Index in outcomeMeasures; one of the indices in #judge_outcomes"
        },
        "j2": {
          "type": "object",
          "required": [
            "experimental_group_ids",
            "control_group_id",
            "evidence"
          ],
          "properties": {
            "experimental_group_ids": {
              "type": "array",
              "items": {
                "type": "string",
                "pattern": "^OG[0-9]{3}$"
              }
            },
            "control_group_id": {
              "type": [
                "string",
                "null"
              ],
              "pattern": "^OG[0-9]{3}$"
            },
            "evidence": {
              "type": "array",
              "items": {
                "$ref": "#/$defs/evidence"
              }
            },
            "pooled_control_group_ids": {
              "type": "array",
              "items": {
                "type": "string",
                "pattern": "^OG[0-9]{3}$"
              },
              "description": "Other groups of the same control kind (e.g. one placebo per dose cohort); pooled with the control"
            }
          }
        },
        "j3": {
          "type": "object",
          "required": [
            "comparison_type",
            "evidence"
          ],
          "properties": {
            "comparison_type": {
              "enum": [
                "SUPERIORITY",
                "NON_INFERIORITY",
                "EQUIVALENCE",
                "NO_CONTROL"
              ]
            },
            "evidence": {
              "$ref": "#/$defs/evidence"
            }
          }
        },
        "j4": {
          "type": "object",
          "required": [
            "better",
            "favorable_category_index",
            "evidence"
          ],
          "properties": {
            "better": {
              "enum": [
                "HIGHER",
                "LOWER",
                null
              ]
            },
            "favorable_category_index": {
              "type": [
                "integer",
                "null"
              ],
              "minimum": 0
            },
            "evidence": {
              "$ref": "#/$defs/evidence"
            }
          }
        },
        "j5": {
          "type": "object",
          "required": [
            "class_index",
            "evidence"
          ],
          "properties": {
            "class_index": {
              "type": [
                "integer",
                "null"
              ],
              "minimum": 0
            },
            "evidence": {
              "anyOf": [
                {
                  "$ref": "#/$defs/evidence"
                },
                {
                  "type": "null"
                }
              ]
            }
          }
        },
        "j6": {
          "type": "array",
          "items": {
            "type": "object",
            "required": [
              "analysis_index",
              "one_sided",
              "evidence"
            ],
            "properties": {
              "analysis_index": {
                "type": "integer",
                "minimum": 0
              },
              "one_sided": {
                "type": "boolean"
              },
              "evidence": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/evidence"
                  },
                  {
                    "type": "null"
                  }
                ]
              }
            }
          }
        },
        "j7": {
          "type": "object",
          "required": [
            "outcome_type",
            "evidence"
          ],
          "properties": {
            "outcome_type": {
              "enum": [
                "EFFICACY",
                "SAFETY",
                "PHARMACOKINETIC",
                "FEASIBILITY",
                "OTHER"
              ]
            },
            "evidence": {
              "$ref": "#/$defs/evidence"
            }
          }
        }
      }
    }
  },
  "properties": {
    "schema_version": {
      "const": "1.3"
    },
    "nct_id": {
      "type": "string",
      "pattern": "^NCT[0-9]{8}$"
    },
    "agent": {
      "enum": [
        "A",
        "B",
        "ADJUDICATOR"
      ]
    },
    "model": {
      "type": "string"
    },
    "j1": {
      "type": "object",
      "required": [
        "category",
        "subtype",
        "evidence"
      ],
      "properties": {
        "category": {
          "enum": [
            "BUSINESS_FUNDING",
            "ENROLLMENT",
            "MIXED",
            "DATA_LINKED",
            "OTHER",
            "UNCLEAR"
          ]
        },
        "subtype": {
          "enum": [
            "EXPLICIT_BUSINESS",
            "FUNDING",
            "UNSPECIFIED_SPONSOR_DECISION",
            null
          ]
        },
        "evidence": {
          "anyOf": [
            {
              "$ref": "#/$defs/evidence"
            },
            {
              "type": "null"
            }
          ]
        }
      }
    },
    "outcomes": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/outcome"
      }
    },
    "notes": {
      "type": "string",
      "maxLength": 300
    }
  }
}
```
