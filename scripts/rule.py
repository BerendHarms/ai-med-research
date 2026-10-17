"""Positive-signal rule (PREREGISTRATION.md sections 4, 6, 7). Scripts do all arithmetic here;
agent judgments (J2-J6) arrive as input.

evaluate_trial(record, judgment) -> result dict
screen_outcomes(record)          -> which PRIMARY outcomes have data a test could use

Usage: python3 scripts/rule.py <raw_dir> <judgments_dir> <out_dir>
"""
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stats  # noqa: E402

ALPHA = 0.05
NI_TYPES = ("NON_INFERIORITY", "EQUIVALENCE")
PCT_UNIT = re.compile(r"percent|percentage|%", re.I)
PERSON_UNIT = re.compile(r"participant|patient|subject|people|person|individual", re.I)
JUDGED_OUTCOMES_PER_ROUND = 3


def norm(s):
    return re.sub(r"[^A-Z0-9]+", "_", (s or "").upper()).strip("_")


def num(s):
    try:
        v = float(str(s).replace(",", ""))
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


# ---------------------------------------------------------------- data access

def primary_indices(record):
    oms = record.get("resultsSection", {}).get("outcomeMeasuresModule", {}).get("outcomeMeasures", []) or []
    return [i for i, om in enumerate(oms) if om.get("type") == "PRIMARY"]


def outcome(record, index):
    return record["resultsSection"]["outcomeMeasuresModule"]["outcomeMeasures"][index]


def denominators(om, class_index):
    classes = om.get("classes") or []
    if class_index is not None and class_index < len(classes) and classes[class_index].get("denoms"):
        source = classes[class_index]["denoms"]
    else:
        source = om.get("denoms") or []
    if not source:
        return {}
    return {c["groupId"]: num(c.get("value")) for c in source[0].get("counts", [])}


def measurements(om, class_index, category_index):
    classes = om.get("classes") or []
    if class_index is None or class_index >= len(classes):
        return {}
    cats = classes[class_index].get("categories") or []
    if category_index is None or category_index >= len(cats):
        return {}
    return {m["groupId"]: m for m in cats[category_index].get("measurements", [])}


def categories(om, class_index):
    classes = om.get("classes") or []
    if class_index is None or not 0 <= class_index < len(classes):
        return []
    return classes[class_index].get("categories") or []


def default_class(om, j5_index):
    """J5 picks the latest time point. Without a J5 choice: the first class in posted order."""
    classes = om.get("classes") or []
    if j5_index is not None:
        return j5_index
    return 0 if classes else None


# ---------------------------------------------------------------- screen (no judgments needed)

def _ci_usable(analysis):
    return (num(analysis.get("ciLowerLimit")) is not None and num(analysis.get("ciUpperLimit")) is not None
            and num(analysis.get("ciPctValue")) is not None and analysis.get("ciNumSides") == "TWO_SIDED")


def analysis_usable(analysis):
    return stats.parse_p(analysis.get("pValue")) is not None or _ci_usable(analysis)


def data_reason(om):
    """None if a Level A or Level B test is possible for some group pair, else a reason code."""
    if len(om.get("groups") or []) < 2:
        return "NO_CONTROL"
    if any(analysis_usable(a) for a in om.get("analyses") or []):
        return None
    param, disp = norm(om.get("paramType")), norm(om.get("dispersionType"))
    has_denoms = bool(om.get("denoms")) or any(c.get("denoms") for c in om.get("classes") or [])
    if param == "COUNT_OF_PARTICIPANTS":
        return None if has_denoms else "NO_DENOMINATOR"
    if param == "NUMBER":
        unit = om.get("unitOfMeasure") or ""
        if not (PCT_UNIT.search(unit) and PERSON_UNIT.search(unit)):
            return "UNSUPPORTED_PARAM"
        return None if has_denoms else "NO_DENOMINATOR"
    if param == "MEAN":
        if disp not in ("STANDARD_DEVIATION", "STANDARD_ERROR", "95_CONFIDENCE_INTERVAL"):
            return "NO_DISPERSION"
        return None if has_denoms else "NO_DENOMINATOR"
    if param == "LEAST_SQUARES_MEAN":
        return None if disp in ("STANDARD_ERROR", "95_CONFIDENCE_INTERVAL") else "NO_DISPERSION"
    if param == "GEOMETRIC_MEAN":
        if disp == "95_CONFIDENCE_INTERVAL":
            return None
        if disp == "GEOMETRIC_COEFFICIENT_OF_VARIATION":
            return None if has_denoms else "NO_DENOMINATOR"
        return "NO_DISPERSION"
    return "UNSUPPORTED_PARAM"


def screen_outcomes(record):
    """[(outcome_index, reason_or_None)] for every PRIMARY outcome, in posted order."""
    return [(i, data_reason(outcome(record, i))) for i in primary_indices(record)]


def outcomes_to_judge(record, already_judged=()):
    """The next data-eligible PRIMARY outcomes that still need agent judgments."""
    eligible = [i for i, reason in screen_outcomes(record) if reason is None and i not in already_judged]
    return eligible[:JUDGED_OUTCOMES_PER_ROUND]


# ---------------------------------------------------------------- direction from group values

def group_value(om, gid, class_index, fav_cat):
    cats = categories(om, class_index)
    cat = fav_cat if fav_cat is not None else (0 if len(cats) == 1 else None)
    m = measurements(om, class_index, cat).get(gid)
    value = num(m.get("value")) if m else None
    if norm(om.get("paramType")) == "COUNT_OF_PARTICIPANTS":
        n = denominators(om, class_index).get(gid)
        return value / n if (value is not None and n) else None
    return value


def weighted_value(om, gids, class_index, fav_cat):
    """Denominator-weighted mean of the group values (a pooled proportion for counts)."""
    dens = denominators(om, class_index)
    vals, weights = [], []
    for g in gids:
        v = group_value(om, g, class_index, fav_cat)
        if v is None:
            return None
        vals.append(v)
        weights.append(dens.get(g) or 1.0)
    if not vals:
        return None
    return sum(v * w for v, w in zip(vals, weights)) / sum(weights)


def direction(om, exp_ids, control_ids, class_index, j4):
    """+1 favors experimental, -1 favors control, None unknown."""
    better = j4.get("better")
    fav_cat = j4.get("favorable_category_index")
    if better is None and fav_cat is not None:
        better = "HIGHER"
    if better not in ("HIGHER", "LOWER"):
        return None
    exp = weighted_value(om, exp_ids, class_index, fav_cat)
    ctrl = weighted_value(om, control_ids, class_index, fav_cat)
    if exp is None or ctrl is None or exp == ctrl:
        return None
    sign = 1 if exp > ctrl else -1
    return sign if better == "HIGHER" else -sign


# ---------------------------------------------------------------- Level A and Level B

def level_a(analysis, threshold, one_sided):
    """(significant, detail) or None if the analysis has neither usable p nor usable CI."""
    parsed = stats.parse_p(analysis.get("pValue"))
    if parsed is not None:
        return stats.p_is_significant(parsed, threshold, one_sided), {
            "test": "posted_p", "p_raw": analysis.get("pValue"), "one_sided": one_sided}
    if _ci_usable(analysis) and num(analysis["ciPctValue"]) >= 100 * (1 - threshold) - 1e-9:
        lo, hi = num(analysis["ciLowerLimit"]), num(analysis["ciUpperLimit"])
        null = 1.0 if "ratio" in (analysis.get("paramType") or "").lower() else 0.0
        return (lo > null or hi < null), {"test": "posted_ci", "ci": [lo, hi], "null": null,
                                          "ci_pct": num(analysis["ciPctValue"])}
    return None  # no p-value, and no interval at the needed level


def _summary(om, gid, class_index, cat, param, disp):
    """Per-group summary for a Level B test, or a reason code (str)."""
    m = measurements(om, class_index, cat).get(gid)
    v = num(m.get("value")) if m else None
    if v is None:
        return "NO_RESULTS_DATA"
    n = denominators(om, class_index).get(gid)
    if param in ("COUNT_OF_PARTICIPANTS", "NUMBER"):
        if not n:
            return "NO_DENOMINATOR"
        x = round(v * n / 100) if param == "NUMBER" else v
        x, n = int(round(x)), int(round(n))
        return {"x": x, "n": n} if 0 <= x <= n else "DATA_INCONSISTENT"
    if param == "MEAN":
        if not n:
            return "NO_DENOMINATOR"
        if disp == "STANDARD_DEVIATION":
            sd = num(m.get("spread"))
        elif disp == "STANDARD_ERROR":
            se = num(m.get("spread"))
            sd = se * math.sqrt(n) if se is not None else None
        elif disp == "95_CONFIDENCE_INTERVAL":
            lo, hi = num(m.get("lowerLimit")), num(m.get("upperLimit"))
            sd = stats.se_from_ci95(lo, hi) * math.sqrt(n) if None not in (lo, hi) else None
        else:
            return "NO_DISPERSION"
        return {"mean": v, "sd": sd, "n": n} if sd is not None else "NO_DISPERSION"
    log = param == "GEOMETRIC_MEAN"
    if log and v <= 0:
        return "DATA_INCONSISTENT"
    if disp == "95_CONFIDENCE_INTERVAL":
        lo, hi = num(m.get("lowerLimit")), num(m.get("upperLimit"))
        if lo is None or hi is None or (log and (lo <= 0 or hi <= 0)):
            return "NO_DISPERSION"
        se = stats.se_from_ci95(math.log(lo), math.log(hi)) if log else stats.se_from_ci95(lo, hi)
    elif disp == "STANDARD_ERROR" and not log:
        se = num(m.get("spread"))
    elif disp == "GEOMETRIC_COEFFICIENT_OF_VARIATION" and log:
        cv = num(m.get("spread"))
        if cv is None:
            return "NO_DISPERSION"
        if not n:
            return "NO_DENOMINATOR"
        se = math.sqrt(math.log1p((cv / 100) ** 2)) / math.sqrt(n)
    else:
        return "NO_DISPERSION"
    if se is None:
        return "NO_DISPERSION"
    return {"est": math.log(v) if log else v, "se": se}


def pool(param, items):
    """Pool several control groups into one (amendment v1.1 h). One group is returned unchanged."""
    if len(items) == 1:
        return items[0]
    if param in ("COUNT_OF_PARTICIPANTS", "NUMBER"):
        return {"x": sum(i["x"] for i in items), "n": sum(i["n"] for i in items)}
    if param == "MEAN":
        big_n = sum(i["n"] for i in items)
        mean = sum(i["n"] * i["mean"] for i in items) / big_n
        ss = sum((i["n"] - 1) * i["sd"] ** 2 + i["n"] * (i["mean"] - mean) ** 2 for i in items)
        return {"mean": mean, "sd": math.sqrt(ss / (big_n - 1)), "n": big_n}
    weights = [1 / i["se"] ** 2 for i in items]  # inverse-variance (fixed effect)
    return {"est": sum(w * i["est"] for w, i in zip(weights, items)) / sum(weights),
            "se": 1 / math.sqrt(sum(weights))}


LEVEL_B_PARAMS = ("COUNT_OF_PARTICIPANTS", "NUMBER", "MEAN", "LEAST_SQUARES_MEAN", "GEOMETRIC_MEAN")


def level_b(om, exp_id, control_ids, class_index, j4):
    """(p, detail) or (None, reason). Several control ids are pooled."""
    param, disp = norm(om.get("paramType")), norm(om.get("dispersionType"))
    if param not in LEVEL_B_PARAMS:
        return None, "UNSUPPORTED_PARAM"
    if param == "NUMBER":
        unit = om.get("unitOfMeasure") or ""
        if not (PCT_UNIT.search(unit) and PERSON_UNIT.search(unit)):
            return None, "UNSUPPORTED_PARAM"
    cats = categories(om, class_index)
    if not cats:
        return None, "NO_RESULTS_DATA"
    fav_cat = j4.get("favorable_category_index")
    cat = fav_cat if fav_cat is not None else (0 if len(cats) == 1 else None)
    if cat is None:
        return None, "DIRECTION_UNCLEAR"
    e = _summary(om, exp_id, class_index, cat, param, disp)
    if isinstance(e, str):
        return None, e
    cs = [_summary(om, c, class_index, cat, param, disp) for c in control_ids]
    bad = next((c for c in cs if isinstance(c, str)), None)
    if bad:
        return None, bad
    c = pool(param, cs)
    try:
        if param in ("COUNT_OF_PARTICIPANTS", "NUMBER"):
            p = stats.fisher_exact_two_sided(e["x"], e["n"] - e["x"], c["x"], c["n"] - c["x"])
            return p, {"test": "fisher", "table": [[e["x"], e["n"] - e["x"]], [c["x"], c["n"] - c["x"]]]}
        if param == "MEAN":
            t_, df, p = stats.welch_t_test(e["mean"], e["sd"], e["n"], c["mean"], c["sd"], c["n"])
            return p, {"test": "welch_t", "t": t_, "df": df}
        z, p = stats.z_test_from_se(e["est"], e["se"], c["est"], c["se"])
        return p, {"test": "z_log" if param == "GEOMETRIC_MEAN" else "z", "z": z}
    except (ValueError, ZeroDivisionError):
        return None, "DATA_INCONSISTENT"


# ---------------------------------------------------------------- outcome and trial

def select_comparisons(analyses, exp, controls, excluded):
    """For each experimental group, the first posted superiority analysis against a control group
    (section 7.1). Groups without a usable analysis go to Level B."""
    chosen, level_b_groups = [], []
    for g in exp:
        pick = None
        for a_idx, a in enumerate(analyses):
            gids = set(a.get("groupIds") or [])
            others = gids - set(controls)
            if gids & set(controls) and others and others <= set(exp) and g in others \
                    and not norm(a.get("nonInferiorityType")).startswith(NI_TYPES):
                pick = a_idx
                break
        if pick is not None and pick not in excluded and analysis_usable(analyses[pick]):
            if pick not in chosen:
                chosen.append(pick)
        else:
            level_b_groups.append(g)
    return chosen, level_b_groups


def evaluate_outcome(om, oj):
    reason = data_reason(om)
    if reason:
        return {"category": "NOT_ASSESSABLE", "reason": reason}
    ctype = (oj.get("j3") or {}).get("comparison_type")
    if ctype in ("NON_INFERIORITY", "EQUIVALENCE"):
        return {"category": "NI_OR_EQUIVALENCE", "reason": None}
    j2 = oj.get("j2") or {}
    control, exp = j2.get("control_group_id"), list(j2.get("experimental_group_ids") or [])
    if ctype == "NO_CONTROL" or not control or not exp:
        return {"category": "NOT_ASSESSABLE", "reason": "NO_CONTROL"}
    controls = [control] + [g for g in j2.get("pooled_control_group_ids") or [] if g != control and g not in exp]
    j4 = oj.get("j4") or {}
    class_index = default_class(om, (oj.get("j5") or {}).get("class_index"))
    one_sided = {x["analysis_index"]: bool(x["one_sided"]) for x in oj.get("j6") or []}

    analyses = om.get("analyses") or []
    excluded = set()
    for _ in range(len(analyses) + 1):
        chosen, level_b_groups = select_comparisons(analyses, exp, controls, excluded)
        m = len(chosen) + len(level_b_groups)
        threshold = ALPHA / m
        too_narrow = {a for a in chosen if level_a(analyses[a], threshold, False) is None}
        if not too_narrow:
            break
        excluded |= too_narrow

    comparisons = []
    for a_idx in chosen:
        a = analyses[a_idx]
        groups = sorted(set(a["groupIds"]) - set(controls))
        a_controls = sorted(set(a["groupIds"]) & set(controls))
        sig, detail = level_a(a, threshold, one_sided.get(a_idx, False))
        comparisons.append({"level": "A", "analysis_index": a_idx, "groups": groups, "controls": a_controls,
                            "significant": sig, "direction": direction(om, groups, a_controls, class_index, j4),
                            **detail})
    for g in level_b_groups:
        p, detail = level_b(om, g, controls, class_index, j4)
        if p is None:
            comparisons.append({"level": "B", "groups": [g], "significant": None, "reason": detail})
            continue
        comparisons.append({"level": "B", "groups": [g], "controls": controls, "significant": p < threshold,
                            "p": p, "direction": direction(om, [g], controls, class_index, j4), **detail})

    usable = [c for c in comparisons if c["significant"] is not None]
    base = {"m": m, "threshold": threshold, "class_index": class_index, "comparisons": comparisons}
    if not usable:
        return {"category": "NOT_ASSESSABLE", "reason": comparisons[0].get("reason", "NO_RESULTS_DATA"), **base}
    if any(c["significant"] and c["direction"] is None for c in usable):
        return {"category": "NOT_ASSESSABLE", "reason": "DIRECTION_UNCLEAR", **base}
    fav = any(c["significant"] and c["direction"] > 0 for c in usable)
    unf = any(c["significant"] and c["direction"] < 0 for c in usable)
    category = "CONFLICTING" if fav and unf else "POSITIVE" if fav else "HARMFUL" if unf else "NEGATIVE"
    return {"category": category, "reason": None, **base}


def efficacy_only(record, judged):
    """Sensitivity S8 (amendment v1.2 j): the first PRIMARY outcome, in posted order, that J7 calls
    EFFICACY and that gives an assessable comparison. The shortlist uses this result (amendment k)."""
    saw_efficacy = False
    for i in primary_indices(record):
        om = outcome(record, i)
        if data_reason(om) is not None:
            continue
        if i not in judged:
            return {"category": "NEEDS_JUDGMENT", "reason": None, "outcome_index": i}
        oj = judged[i]
        if (oj.get("j7") or {}).get("outcome_type") != "EFFICACY":
            continue
        saw_efficacy = True
        res = evaluate_outcome(om, oj)
        if res["category"] != "NOT_ASSESSABLE":
            return {"category": res["category"], "reason": res["reason"], "outcome_index": i}
    reason = "NO_ASSESSABLE_EFFICACY_OUTCOME" if saw_efficacy else "NO_EFFICACY_OUTCOME"
    return {"category": "NOT_ASSESSABLE", "reason": reason, "outcome_index": None}


def evaluate_trial(record, judgment):
    """Main rule (section 6) plus S8. S8 is None for schema 1.2 judgments, which have no J7."""
    result = _evaluate_main(record, judgment)
    if (judgment or {}).get("schema_version") != "1.3":
        result["efficacy_only"] = None
    elif result.get("reason") in ("SINGLE_ARM", "NO_RESULTS_DATA") or \
            all(reason is not None for _, reason in screen_outcomes(record)):
        # No primary outcome could be tested at all: S8 keeps the main reason (no J7 exists to judge).
        result["efficacy_only"] = {"category": "NOT_ASSESSABLE", "reason": result["reason"], "outcome_index": None}
    else:
        judged = {o["outcome_index"]: o for o in judgment.get("outcomes", [])}
        result["efficacy_only"] = efficacy_only(record, judged)
    return result


def next_round_outcomes(record, judgment):
    """Outcomes for the next judgment round: needed while the main rule or S8 is not settled."""
    res = evaluate_trial(record, judgment)
    pending = res["category"] == "NEEDS_JUDGMENT" or (res.get("efficacy_only") or {}).get("category") == "NEEDS_JUDGMENT"
    if not pending:
        return []
    return outcomes_to_judge(record, {o["outcome_index"] for o in judgment.get("outcomes", [])})


def _evaluate_main(record, judgment):
    nct = record["protocolSection"]["identificationModule"]["nctId"]
    arms = record["protocolSection"].get("armsInterventionsModule", {}).get("armGroups", []) or []
    if len(arms) == 1:
        return {"nct_id": nct, "category": "NOT_ASSESSABLE", "reason": "SINGLE_ARM", "outcome_index": None,
                "strict_first": {"category": "NOT_ASSESSABLE", "reason": "SINGLE_ARM"}}
    prim = primary_indices(record)
    if not prim:
        return {"nct_id": nct, "category": "NOT_ASSESSABLE", "reason": "NO_RESULTS_DATA", "outcome_index": None,
                "strict_first": {"category": "NOT_ASSESSABLE", "reason": "NO_RESULTS_DATA"}}
    judged = {o["outcome_index"]: o for o in (judgment or {}).get("outcomes", [])}
    per_outcome, chosen, needs = [], None, []
    for i in prim:
        om = outcome(record, i)
        if data_reason(om) is None and i not in judged:
            needs.append(i)
            break  # the rule needs this outcome's judgment before it may look further
        res = evaluate_outcome(om, judged.get(i, {}))
        per_outcome.append({"outcome_index": i, **res})
        if res["category"] != "NOT_ASSESSABLE":
            chosen = per_outcome[-1]
            break
    first = per_outcome[0] if per_outcome and per_outcome[0]["outcome_index"] == prim[0] else None
    result = {"nct_id": nct, "per_outcome": per_outcome,
              "strict_first": {"category": first["category"], "reason": first["reason"]} if first else None}
    if needs:
        return {**result, "category": "NEEDS_JUDGMENT", "reason": None, "outcome_index": needs[0]}
    if chosen:
        return {**result, "category": chosen["category"], "reason": chosen["reason"],
                "outcome_index": chosen["outcome_index"]}
    return {**result, "category": "NOT_ASSESSABLE", "reason": per_outcome[0]["reason"], "outcome_index": None}


def main():
    raw_dir, judgments_dir, out_dir = map(pathlib.Path, sys.argv[1:4])
    out_dir.mkdir(parents=True, exist_ok=True)
    for jf in sorted(judgments_dir.glob("NCT*.json")):
        judgment = json.loads(jf.read_text())
        record = json.loads((raw_dir / jf.name).read_text())
        (out_dir / jf.name).write_text(json.dumps(evaluate_trial(record, judgment), indent=1) + "\n")


if __name__ == "__main__":
    main()
