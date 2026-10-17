# J7-only task (dry run, 2026-10-18)

This task tests judgment J7 (outcome type) on its own. The other judgments (J1–J6) were already made
for these extracts in the phase 1a dry run.

1. Read `prompts/agent_judgment.md`. The section **"J7 — Outcome type"** is the rule you apply.
   The "Input" and "Evidence rules" sections also apply.
2. For each extract file in your batch, classify every outcome index listed in its first line
   (`#judge_outcomes`).
3. Write one JSON file per extract to your output folder. Same file name as the extract, with
   `.json` instead of `.txt` (so `NCT00520351.r2.txt` becomes `NCT00520351.r2.json`):

```json
{
  "nct_id": "NCT........",
  "agent": "<A or B, as given in your task>",
  "model": "<as given in your task>",
  "outcomes": [
    {"outcome_index": 0, "j7": {"outcome_type": "EFFICACY", "evidence": {"path": "...", "quote": "..."}}}
  ],
  "notes": ""
}
```

Evidence is required for every outcome: a path from the extract (usually the outcome title) and an
exact quote of 2–12 words from that line's value. Use `notes` (under 300 characters) only for a real doubt.
