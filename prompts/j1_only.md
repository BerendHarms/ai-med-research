# J1-only task: stop-reason strings (pilot step 6, 2026-11-03)

This task applies judgment J1 (why did the trial stop?) to stop-reason strings alone, without the
trial records. It is the classifier step that, in the main run, sorts all 6,616 stop reasons into groups.

1. Read `prompts/agent_judgment.md`. The section **"J1 — Why did the trial stop?"** (categories and
   subtypes) is the rule you apply. The "Evidence rules" also apply.
2. Your input file has one line per trial: `<NCT id><TAB><stop reason, JSON-encoded>`.
3. Write ONE JSON file for the whole batch (no other text in the file):

```json
{
  "agent": "<A or B, as given in your task>",
  "model": "<as given in your task>",
  "batch": "<input file name without .txt>",
  "items": [
    {"nct_id": "NCT........",
     "j1": {"category": "BUSINESS_FUNDING", "subtype": "EXPLICIT_BUSINESS",
            "evidence": {"path": "whyStopped", "quote": "..."}},
     "notes": ""}
  ]
}
```

- One item per input line, in input order. Every line gets an item.
- `evidence.path` is always `"whyStopped"`. `quote` is an exact substring of the decoded stop reason:
  2–12 words (the whole string if it is shorter). Evidence may be `null` only for `UNCLEAR`.
- `subtype` only for `BUSINESS_FUNDING`; otherwise `null`.
- `notes` (under 300 characters) only for a real doubt; else `""` or leave it out.

## Adjudication (adjudicator only)

Follow `prompts/adjudicator.md`. For each disputed item you get the stop reason, the J1 of agent A,
the J1 of agent B, the fields where they disagree, and any verification errors. Write one file in the
format above with `"agent": "ADJUDICATOR"` and one item per disputed NCT id.
