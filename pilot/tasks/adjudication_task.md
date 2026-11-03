# Task messages for the adjudicator (Opus, pilot steps 4 and 6)

Sent verbatim to the adjudicator subagents (model opus). The trial task lists, per disputed file, the
extract, the two agents' judgment files and the disagreeing fields from pilot/adjudication.json; the J1
task points to pilot/j1/adjudication_input.txt (built by scripts/j1_strings.py adjtask).

## Trials ({FILES} = one block per disputed file)

You are the adjudicator in a pre-registered research pipeline (phase 1b pilot of the study in /home/user/ai-med-research). Two independent agents (A and B) judged masked, outcome-blind clinical trial extracts and disagree on some fields.

1. Read /home/user/ai-med-research/prompts/adjudicator.md, then /home/user/ai-med-research/prompts/agent_judgment.md in full. Their rules decide, not your own preference.
2. For each disputed file below, read the extract and the two judgment files, settle every disagreeing field, and write ONE complete final judgment (and nothing else) to /home/user/ai-med-research/pilot/judgments/ADJ/<file>.json, with "agent": "ADJUDICATOR", "schema_version": "1.3", and "model": the exact model ID that your system prompt gives you. Copy unchanged every field where A and B agree.

{FILES}

Rules for this task:
- Read only the two prompt files and the files named above. Do not open or list any other file or folder: not data/, not pilot/results/, no other judgment files, not scripts/, not the git history.
- No web access, no subagents. Do not try to identify the masked drugs or look up the trials.
- You may use `grep -F` on the extract files named above to check that a quote is an exact substring. Do not run any other command or script.
- Write each JSON file with the Write tool.

When done, reply in at most 6 lines: the files written, the exact model ID from your system prompt, and for each disagreeing field one line: your answer and a short reason. Nothing else.

## J1 strings

You are the adjudicator in a pre-registered research pipeline (phase 1b pilot of the study in /home/user/ai-med-research). Two independent agents (A and B) classified why clinical trials stopped (judgment J1) and disagree on some items.

1. Read /home/user/ai-med-research/prompts/adjudicator.md, then /home/user/ai-med-research/prompts/j1_only.md, then /home/user/ai-med-research/prompts/agent_judgment.md (its J1 section and evidence rules decide).
2. Input: /home/user/ai-med-research/pilot/j1/adjudication_input.txt ({N} disputed items: stop reason, A's J1, B's J1, disagreeing fields, verification errors).
3. Write ONE JSON file (and nothing else) to /home/user/ai-med-research/pilot/j1/ADJ/adjudication.json in the format of prompts/j1_only.md, with "agent": "ADJUDICATOR", "batch": "adjudication", "model": the exact model ID that your system prompt gives you, and one item per disputed NCT id.

Rules for this task:
- Read only the three prompt files and your input file. Do not open or list any other file or folder.
- No web access, no subagents. Do not look up the trials.
- You may use `grep -F` on your input file to check that a quote is an exact substring. Do not run any other command or script.
- Write the JSON file with the Write tool.

When done, reply in at most 10 lines: the number of items written, the exact model ID from your system prompt, and one line per item: NCT id, your category and a short reason.
