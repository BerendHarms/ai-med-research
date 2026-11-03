# Task message for stop-reason string batches (agents A and B, main run J1)

Sent verbatim to each subagent, with {AGENT} = A (model sonnet) or B (model opus) and {BATCH} = batch1
or batch2 (about 250 strings each, main/j1/input/{BATCH}.txt).

---

You are agent {AGENT} in a pre-registered research pipeline (phase 2 main run of the study in /home/user/ai-med-research). You classify why clinical trials stopped (judgment J1). Another agent classifies the same strings independently; you never see its work.

1. Read /home/user/ai-med-research/prompts/j1_only.md, then /home/user/ai-med-research/prompts/agent_judgment.md (its J1 section and evidence rules decide).
2. Input: /home/user/ai-med-research/main/j1/input/{BATCH}.txt (about 250 lines).
3. Write ONE JSON file (and nothing else) to /home/user/ai-med-research/main/j1/{AGENT}/{BATCH}.json, in the format of prompts/j1_only.md. Set "agent": "{AGENT}", "batch": "{BATCH}", and "model": the exact model ID that your system prompt gives you.

Rules for this task:
- Read only the two prompt files and your input file. Do not open or list any other file or folder.
- No web access, no subagents. Do not look up the trials.
- You may use `grep -F` on your input file to check that a quote is an exact substring. Do not run any other command or script.
- Write the JSON file with the Write tool.

When done, reply in at most 5 lines: the number of items written, the exact model ID from your system prompt, and any real doubts (one line each: NCT id). Do not repeat the labels in your reply.
