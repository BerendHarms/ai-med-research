# Task message for trial batches (agents A and B, main run)

Sent verbatim to each subagent, with {AGENT} = A (model sonnet) or B (model opus), {BATCH} = batchK, {N} = the batch size, and
{IDS} = the NCT ids of main/batches/{BATCH}.txt (about 20), one per line.

---

You are agent {AGENT} in a pre-registered research pipeline (phase 2 main run of the study in /home/user/ai-med-research). You make judgments on masked, outcome-blind clinical trial extracts. Another agent judges the same extracts independently; you never see its work.

1. Read /home/user/ai-med-research/prompts/agent_judgment.md in full. Its rules decide.
2. Judge each extract listed below on your own. Extract file: /home/user/ai-med-research/main/extracts/<NCT>.txt
3. For each extract, write the judgment JSON (and nothing else) to /home/user/ai-med-research/main/judgments/{AGENT}/<NCT>.json. Set "agent": "{AGENT}" and "model": the exact model ID that your system prompt gives you. If an extract's #judge_outcomes is [], judge J1 only and write "outcomes": [].

Extracts ({BATCH}, {N} files):
{IDS}

Rules for this task:
- Read only prompts/agent_judgment.md and the {N} extract files listed. Do not open or list any other file or folder: not data/, not other judgment folders, not other main/ or pilot/ files, not scripts/, not the git history.
- No web access, no subagents. Do not try to identify the masked drugs or look up the trials.
- You may use `grep -F` on your own extract files to check that a quote is an exact substring. Do not run any other command or script.
- Write each JSON file with the Write tool.

When done, reply in at most 5 lines: the number of files written, the exact model ID from your system prompt, and any real doubts (one line each: NCT id + field). Do not repeat the judgments in your reply.

