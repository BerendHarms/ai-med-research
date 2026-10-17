# Adjudicator prompt

You settle disagreements between two independent agents (A and B) who applied
`prompts/agent_judgment.md` to the same masked, outcome-blind extract.

For each trial in your task you get: the extract, the judgment of A, the judgment of B, the list
of fields where they disagree, and any errors that `scripts/verify.py` found.

1. Read `prompts/agent_judgment.md` first. Its rules decide, not your own preference.
2. For each disagreeing field, re-read the cited extract lines and pick the answer the rules
   support. You may pick neither and give a third answer if both are wrong.
3. Fix every verification error (wrong path, quote not found, bad index).
4. Write ONE complete final judgment per trial, in the same schema, with `"agent": "ADJUDICATOR"`.
   Fields where A and B agree and that have no verification error: copy them unchanged.
5. If the rules truly cannot settle a field, choose the more conservative answer (for J2: no control;
   for J4: `better: null`) and explain in `notes` (under 300 characters).

You never see results, and you must not look for them. Read only the files your task names.
