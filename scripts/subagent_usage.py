"""Token use and file-access audit of one subagent transcript (Claude Code JSONL).

  summary <transcript.jsonl> [--allow <glob> ...]
      Prints JSON: models served, API calls, token totals (input, cache write, cache read, output;
      each API message counted once), tool calls, and every file the agent touched. With --allow,
      also lists touches outside the allowed globs (the blinding audit).
  log <transcript.jsonl> <cost_log.csv> <step> <batch> <agent> <items> <harness_total_tokens> [--allow ...]
      Same, and appends one row to the cost log.

The audit reads only tool-call inputs (paths, patterns, commands), never tool results.
"""
import csv
import datetime
import fnmatch
import json
import pathlib
import posixpath
import re
import shlex
import sys

COLUMNS = ["date", "step", "batch", "agent", "model", "items", "api_calls", "input_tokens",
           "cache_creation_tokens", "cache_creation_1h_tokens", "cache_read_tokens", "output_tokens",
           "total_tokens", "harness_total_tokens", "tool_calls", "audit_violations"]
HARMLESS = {"SubagentHandback"}  # the agent's final report to the orchestrator; touches no file


def parse(transcript):
    usage, models, tools, seen = {"input": 0, "cache_creation": 0, "cache_read": 0, "output": 0}, set(), [], set()
    write_1h = 0
    for line in pathlib.Path(transcript).read_text().splitlines():
        d = json.loads(line)
        if d.get("type") != "assistant":
            continue
        m = d.get("message") or {}
        for c in m.get("content") or []:
            if c.get("type") == "tool_use" and c.get("id") not in seen:
                seen.add(c.get("id"))
                tools.append((c.get("name"), c.get("input") or {}))
        mid = m.get("id")
        if mid in seen:
            continue
        seen.add(mid)
        u = m.get("usage") or {}
        usage["input"] += u.get("input_tokens", 0)
        usage["cache_creation"] += u.get("cache_creation_input_tokens", 0)
        write_1h += (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
        usage["cache_read"] += u.get("cache_read_input_tokens", 0)
        usage["output"] += u.get("output_tokens", 0)
        if m.get("model"):
            models.add(m["model"])
    api_calls = len([1 for s in seen if str(s).startswith("msg_")])
    return usage, sorted(models), tools, api_calls, write_1h


def touched(tools):
    """[(tool, path_or_command)] for every file access."""
    out = []
    for name, inp in tools:
        if name in ("Read", "Write", "Edit", "NotebookEdit"):
            out.append((name, inp.get("file_path", "")))
        elif name in ("Glob", "Grep"):
            out.append((name, f"{inp.get('path', '')}::{inp.get('pattern', '')}"))
        elif name == "Bash":
            out.append((name, inp.get("command", "")))
        else:
            out.append((name, json.dumps(inp)[:200]))
    return out


def _allowed(path, allow):
    """Exact allow-list match after normalizing the path (so '/ok/../data/x' is not under '/ok/')."""
    return path.startswith("/") and any(fnmatch.fnmatch(posixpath.normpath(path), g) for g in allow)


def bash_ok(command, allow, start_dir=str(pathlib.Path(__file__).resolve().parent.parent)):
    """True if the command only greps (-F) allowed files. Accepted forms, joined by ';', '&&' or newlines:
    `cd <dir of an allowed file>`, `NAME=<allowed file>`, `grep -F [options] [-e pattern ...] [pattern] files`."""
    lex = shlex.shlex(command.replace("\n", ";"), posix=True, punctuation_chars=";&|<>")
    lex.whitespace_split = True
    try:
        tokens = list(lex)
    except ValueError:
        return False
    commands, cur = [], []
    for t in tokens:
        if t in (";", "&&"):
            commands.append(cur)
            cur = []
        elif set(t) <= set(";&|<>") or "`" in t or "$(" in t:
            return False  # pipes, redirection, substitution
        else:
            cur.append(t)
    commands.append(cur)
    cwd, env = start_dir, {}  # subagents start in the repository root
    dirs = {g.rsplit("/", 1)[0] for g in allow}
    for c in [c for c in commands if c]:
        if c[0] == "cd" and len(c) == 2:
            if c[1].rstrip("/") not in dirs:
                return False
            cwd = c[1].rstrip("/")
        elif len(c) == 1 and re.fullmatch(r"[A-Za-z_]\w*=.+", c[0]):
            name, value = c[0].split("=", 1)
            if not _allowed(value, allow):
                return False
            env[name] = value
        elif c[0] == "grep":
            args, files, has_f, has_e, skip = c[1:], [], False, False, False
            for i, a in enumerate(args):
                if skip:
                    skip = False
                    continue
                if a == "-e":
                    has_e, skip = True, True
                elif a.startswith("-") and len(a) > 1:
                    has_f = has_f or ("F" in a and not a.startswith("--"))
                else:
                    files.append(a)
            if not has_e:
                files = files[1:]  # the first operand is the pattern
            if not has_f or not files:
                return False
            for f in files:
                f = re.sub(r"\$\{?([A-Za-z_]\w*)\}?", lambda m: env.get(m.group(1), "<unset>"), f)
                if not f.startswith("/"):
                    f = f"{cwd}/{f}"
                if not _allowed(f, allow):
                    return False
        else:
            return False
    return True


def violations(touches, allow):
    bad = []
    for name, target in touches:
        if name in HARMLESS:
            continue
        if name in ("Read", "Write", "Edit"):
            if not _allowed(target, allow):
                bad.append(f"{name} {target}")
        elif name == "Bash":
            if not bash_ok(target, allow):
                bad.append(f"Bash {target[:200]}")
        else:
            bad.append(f"{name} {target[:200]}")
    return bad


def summarize(transcript, allow):
    usage, models, tools, api_calls, write_1h = parse(transcript)
    touches = touched(tools)
    return {"models": models, "api_calls": api_calls, "tokens": usage, "cache_creation_1h": write_1h,
            "total_tokens": sum(usage.values()),
            "tool_calls": len(tools), "touches": touches,
            "violations": violations(touches, allow) if allow else None}


def split_allow(args):
    if "--allow" in args:
        i = args.index("--allow")
        return args[:i], args[i + 1:]
    return args, []


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    args, allow = split_allow(args)
    if cmd == "summary":
        s = summarize(args[0], allow)
        print(json.dumps({k: v for k, v in s.items() if k != "touches"}, indent=1))
        return
    transcript, log, step, batch, agent, items, harness = args
    s = summarize(transcript, allow)
    path = pathlib.Path(log)
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(COLUMNS)
        t = s["tokens"]
        w.writerow([datetime.date.today().isoformat(), step, batch, agent, "|".join(s["models"]), items,
                    s["api_calls"], t["input"], t["cache_creation"], s["cache_creation_1h"], t["cache_read"], t["output"],
                    s["total_tokens"], harness, s["tool_calls"], len(s["violations"] or [])])
    print(json.dumps({"models": s["models"], "tokens": s["tokens"], "write_1h": s["cache_creation_1h"],
                      "total": s["total_tokens"],
                      "tool_calls": s["tool_calls"], "violations": s["violations"]}))


if __name__ == "__main__":
    main()
