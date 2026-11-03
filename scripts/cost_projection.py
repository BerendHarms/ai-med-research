"""Project the main-run cost from the pilot token log (pilot/PILOT.md: projected main-run cost <= $150).

Cost per row = tokens x list price. Prices: Claude API list prices per million tokens, from the
claude-api skill's model table (cached 2026-10-06); cache writes 1.25x input (5-minute) or 2x (1-hour).
Claude Code cloud credits may not be billed at exactly these rates; the credit balance before and
after the pilot is the direct measure.

Main-run volume:
  - J1 on all 6,616 non-empty stop reasons (PREREGISTRATION.md 3.1).
  - Trial judgments for the multi-arm trials of the primary group (J1 = BUSINESS_FUNDING) and of an
    equal-size ENROLLMENT comparator sample (section 11). Single-arm trials are NOT_ASSESSABLE by script
    and cost no agent tokens. The primary group size is estimated from the pilot's final J1 labels per
    keyword stratum (40 strings each) times the stratum sizes and multi-arm shares of the snapshot.

Usage: python3 scripts/cost_projection.py <cost_log.csv> <j1_final_json> <pilot_trials> <pilot_strings> <out_json>
       [--orchestrator <main_transcript.jsonl> <orchestrator_model>]
"""
import collections
import csv
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from strata import stratum  # noqa: E402
import subagent_usage  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PRICES = {  # $ per million tokens: input, output, cache read
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00, "cache_read": 0.20},
    "claude-opus-5-5": {"input": 4.00, "output": 20.00, "cache_read": 0.20},
}
MAIN_RUN_BUDGET = 150.0
N_STRINGS = 6616
TRIAL_STEPS = ("2_trials", "2_trials_r2", "4_adjudication")
STRING_STEPS = ("6_j1", "6_j1_adjudication")


def cost(model, inp, write_total, write_1h, read, out):
    p = PRICES[model]
    return (inp * p["input"] + (write_total - write_1h) * 1.25 * p["input"] + write_1h * 2.0 * p["input"]
            + read * p["cache_read"] + out * p["output"]) / 1e6


def row_cost(r):
    return cost(r["model"], int(r["input_tokens"]), int(r["cache_creation_tokens"]),
                int(r["cache_creation_1h_tokens"]), int(r["cache_read_tokens"]), int(r["output_tokens"]))


def snapshot_strata():
    manifest = json.loads((ROOT / "data" / "snapshot" / "manifest-2026-10-17.json").read_text())
    rows = [json.loads(line) for line in (ROOT / "data" / "snapshot" / manifest["file"]).read_text().splitlines()]
    size, multi = collections.Counter(), collections.Counter()
    for r in rows:
        s = stratum(r["why_stopped"])
        size[s] += 1
        multi[s] += len(r["arm_types"]) >= 2
    return size, multi


def main():
    args = sys.argv[1:]
    orch = None
    if "--orchestrator" in args:
        i = args.index("--orchestrator")
        orch, orch_model = args[i + 1], args[i + 2]
        args = args[:i]
    log, j1_final, n_trials, n_strings, out = args
    n_trials, n_strings = int(n_trials), int(n_strings)
    with open(log, newline="") as f:
        rows = list(csv.DictReader(f))
    by_step = collections.defaultdict(lambda: {"usd": 0.0, "tokens": 0, "batches": 0})
    for r in rows:
        key = f"{r['step']}:{r['agent']}"
        by_step[key]["usd"] += row_cost(r)
        by_step[key]["tokens"] += int(r["total_tokens"])
        by_step[key]["batches"] += 1
    trial_usd = sum(v["usd"] for k, v in by_step.items() if k.split(":")[0] in TRIAL_STEPS)
    string_usd = sum(v["usd"] for k, v in by_step.items() if k.split(":")[0] in STRING_STEPS)
    per_trial, per_string = trial_usd / n_trials, string_usd / n_strings

    # primary-group size from the final J1 labels per keyword stratum
    final = json.loads(pathlib.Path(j1_final).read_text())["final_category_by_keyword_stratum"]
    size, multi = snapshot_strata()
    primary_all = primary_multi = enrol_all = enrol_multi = 0.0
    for s, counts in final.items():
        n = sum(counts.values())
        share_bf, share_en = counts.get("BUSINESS_FUNDING", 0) / n, counts.get("ENROLLMENT", 0) / n
        primary_all += size[s] * share_bf
        primary_multi += multi[s] * share_bf
        enrol_all += size[s] * share_en
        enrol_multi += multi[s] * share_en
    comparator_multi = primary_all * (enrol_multi / enrol_all if enrol_all else 0)
    main_trials = primary_multi + comparator_multi
    j1_main = per_string * N_STRINGS
    trials_main = per_trial * main_trials
    projection = {"j1_all_strings_usd": j1_main, "trial_judgments_usd": trials_main,
                  "total_agents_usd": j1_main + trials_main}
    fallback_n = math.floor((MAIN_RUN_BUDGET - j1_main) / (2 * per_trial)) if per_trial else None

    report = {"prices_per_mtok": PRICES, "by_step": by_step, "pilot_trial_usd": trial_usd,
              "pilot_string_usd": string_usd, "usd_per_trial": per_trial, "usd_per_string": per_string,
              "tokens_per_trial": sum(v["tokens"] for k, v in by_step.items() if k.split(":")[0] in TRIAL_STEPS) / n_trials,
              "tokens_per_string": sum(v["tokens"] for k, v in by_step.items() if k.split(":")[0] in STRING_STEPS) / n_strings,
              "main_run_volume": {"strings": N_STRINGS, "primary_group_est": primary_all,
                                  "primary_multi_arm_est": primary_multi, "comparator_multi_arm_est": comparator_multi,
                                  "agent_judged_trials_est": main_trials},
              "projection": projection, "budget": MAIN_RUN_BUDGET,
              "within_budget": projection["total_agents_usd"] <= MAIN_RUN_BUDGET,
              "fallback_n_per_group_if_needed": fallback_n}
    if orch:
        s = subagent_usage.summarize(orch, [])
        t = s["tokens"]
        report["orchestrator"] = {"model": orch_model, "tokens": t, "cache_creation_1h": s["cache_creation_1h"],
                                  "usd": cost(orch_model, t["input"], t["cache_creation"], s["cache_creation_1h"],
                                              t["cache_read"], t["output"])}
    pathlib.Path(out).write_text(json.dumps(report, indent=1) + "\n")
    print("pilot cost by step (list prices):")
    for k, v in sorted(by_step.items()):
        print(f"  {k:28s} {v['batches']} batch(es)  {v['tokens']:>9,d} tokens  ${v['usd']:.2f}")
    print(f"per trial (A + B + rounds + adjudication): ${per_trial:.3f}, {report['tokens_per_trial']:,.0f} tokens")
    print(f"per stop-reason string (A + B + adjudication): ${per_string:.4f}, {report['tokens_per_string']:,.0f} tokens")
    v = report["main_run_volume"]
    print(f"main run: {N_STRINGS} strings; primary group ~{v['primary_group_est']:.0f} trials "
          f"(~{v['primary_multi_arm_est']:.0f} multi-arm); comparator multi-arm ~{v['comparator_multi_arm_est']:.0f}; "
          f"agent-judged trials ~{main_trials:.0f}")
    print(f"projected agent cost: J1 ${j1_main:.2f} + trials ${trials_main:.2f} = ${projection['total_agents_usd']:.2f} "
          f"(budget ${MAIN_RUN_BUDGET:.0f}: {'within' if report['within_budget'] else 'OVER'})")
    if orch:
        print(f"orchestrator (this session, {orch_model}): ${report['orchestrator']['usd']:.2f}")


if __name__ == "__main__":
    main()
