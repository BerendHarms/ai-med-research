"""Unit tests for scripts/rule.py on hand-made records. Expected p-values come from
independent routes (closed forms, the stats module's tested primitives, or hand arithmetic)."""
import math
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import rule  # noqa: E402
import stats  # noqa: E402


def make_outcome(param, groups, values, denoms=None, dispersion=None, spreads=None, limits=None,
                 analyses=None, unit="Participants", categories=None, otype="PRIMARY"):
    """values: {gid: value} for one class/one category, or {gid: [v_cat0, v_cat1, ...]} with categories."""
    cats = categories or [None]
    cat_list = []
    for k, title in enumerate(cats):
        ms = []
        for g in groups:
            v = values[g][k] if isinstance(values[g], list) else values[g]
            m = {"groupId": g, "value": str(v)}
            if spreads:
                m["spread"] = str(spreads[g])
            if limits:
                m["lowerLimit"], m["upperLimit"] = str(limits[g][0]), str(limits[g][1])
            ms.append(m)
        cat = {"measurements": ms}
        if title:
            cat["title"] = title
        cat_list.append(cat)
    om = {"type": otype, "title": "outcome", "paramType": param, "unitOfMeasure": unit,
          "groups": [{"id": g, "title": g} for g in groups], "classes": [{"categories": cat_list}]}
    if dispersion:
        om["dispersionType"] = dispersion
    if denoms:
        om["denoms"] = [{"units": "Participants", "counts": [{"groupId": g, "value": str(n)} for g, n in denoms.items()]}]
    if analyses:
        om["analyses"] = analyses
    return om


def make_record(outcomes, n_arms=2):
    return {"protocolSection": {"identificationModule": {"nctId": "NCT00000001"},
                                "armsInterventionsModule": {"armGroups": [{"label": f"arm{i}"} for i in range(n_arms)]}},
            "resultsSection": {"outcomeMeasuresModule": {"outcomeMeasures": outcomes}}}


def judge(index=0, exp=("OG000",), control="OG001", ctype="SUPERIORITY", better="HIGHER", fav_cat=None,
          class_index=None, one_sided=None):
    return {"outcome_index": index,
            "j2": {"experimental_group_ids": list(exp), "control_group_id": control, "evidence": []},
            "j3": {"comparison_type": ctype}, "j4": {"better": better, "favorable_category_index": fav_cat},
            "j5": {"class_index": class_index},
            "j6": [{"analysis_index": a, "one_sided": s} for a, s in (one_sided or {}).items()]}


def run(outcomes, judgments, n_arms=2):
    return rule.evaluate_trial(make_record(outcomes, n_arms), {"outcomes": judgments})


TWO = ["OG000", "OG001"]


class TestPrefilter(unittest.TestCase):
    def test_single_arm(self):
        r = run([make_outcome("MEAN", TWO, {"OG000": 1, "OG001": 2})], [], n_arms=1)
        self.assertEqual((r["category"], r["reason"]), ("NOT_ASSESSABLE", "SINGLE_ARM"))

    def test_no_primary(self):
        r = run([make_outcome("MEAN", TWO, {"OG000": 1, "OG001": 2}, otype="SECONDARY")], [])
        self.assertEqual((r["category"], r["reason"]), ("NOT_ASSESSABLE", "NO_RESULTS_DATA"))

    def test_needs_judgment(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 10}, denoms={"OG000": 50, "OG001": 50})
        r = run([om], [])
        self.assertEqual((r["category"], r["outcome_index"]), ("NEEDS_JUDGMENT", 0))


class TestLevelA(unittest.TestCase):
    def counts(self, analyses, values=None):
        return make_outcome("COUNT_OF_PARTICIPANTS", TWO, values or {"OG000": 30, "OG001": 20},
                            denoms={"OG000": 50, "OG001": 50}, analyses=analyses)

    def test_posted_p_positive(self):
        r = run([self.counts([{"groupIds": TWO, "pValue": "0.003", "nonInferiorityType": "SUPERIORITY"}])], [judge()])
        self.assertEqual(r["category"], "POSITIVE")
        self.assertEqual(r["per_outcome"][0]["comparisons"][0]["level"], "A")

    def test_posted_p_direction_harmful(self):
        r = run([self.counts([{"groupIds": TWO, "pValue": "0.003"}])], [judge(better="LOWER")])
        self.assertEqual(r["category"], "HARMFUL")

    def test_one_sided_doubled(self):
        a = [{"groupIds": TWO, "pValue": "0.03", "pValueComment": "One-sided"}]
        self.assertEqual(run([self.counts(a)], [judge(one_sided={0: True})])["category"], "NEGATIVE")
        self.assertEqual(run([self.counts(a)], [judge(one_sided={0: False})])["category"], "POSITIVE")

    def test_ci_only_ratio(self):
        a = [{"groupIds": TWO, "paramType": "Hazard Ratio (HR)", "ciPctValue": "95", "ciNumSides": "TWO_SIDED",
              "ciLowerLimit": "0.5", "ciUpperLimit": "0.9"}]
        # Event counts: fewer events with the drug, lower is better -> favorable.
        r = run([self.counts(a, {"OG000": 10, "OG001": 20})], [judge(better="LOWER")])
        self.assertEqual(r["category"], "POSITIVE")
        self.assertEqual(r["per_outcome"][0]["comparisons"][0]["test"], "posted_ci")

    def test_ci_only_ratio_crosses_one(self):
        # Excludes 0 but includes 1: not significant for a ratio.
        a = [{"groupIds": TWO, "paramType": "Odds Ratio (OR)", "ciPctValue": "95", "ciNumSides": "TWO_SIDED",
              "ciLowerLimit": "0.8", "ciUpperLimit": "1.3"}]
        self.assertEqual(run([self.counts(a)], [judge()])["category"], "NEGATIVE")

    def test_ci_level_too_low_for_bonferroni(self):
        groups = ["OG000", "OG001", "OG002"]
        ci = {"paramType": "Mean Difference", "ciPctValue": "95", "ciNumSides": "TWO_SIDED",
              "ciLowerLimit": "0.1", "ciUpperLimit": "0.9"}
        om = make_outcome("COUNT_OF_PARTICIPANTS", groups, {"OG000": 26, "OG001": 26, "OG002": 25},
                          denoms={g: 50 for g in groups},
                          analyses=[{"groupIds": ["OG000", "OG002"], **ci}, {"groupIds": ["OG001", "OG002"], **ci}])
        r = run([om], [judge(exp=("OG000", "OG001"), control="OG002")])
        # 95% intervals cannot test at 0.025, so both comparisons fall back to Level B.
        self.assertEqual([c["level"] for c in r["per_outcome"][0]["comparisons"]], ["B", "B"])
        self.assertEqual(r["category"], "NEGATIVE")

    def test_ci_only_difference_crosses_zero(self):
        a = [{"groupIds": TWO, "paramType": "Mean Difference", "ciPctValue": "95", "ciNumSides": "TWO_SIDED",
              "ciLowerLimit": "-0.2", "ciUpperLimit": "0.4"}]
        self.assertEqual(run([self.counts(a)], [judge()])["category"], "NEGATIVE")

    def test_p_wins_over_ci(self):
        a = [{"groupIds": TWO, "pValue": "0.2", "paramType": "Odds Ratio", "ciPctValue": "95",
              "ciNumSides": "TWO_SIDED", "ciLowerLimit": "1.1", "ciUpperLimit": "3.0"}]
        self.assertEqual(run([self.counts(a)], [judge()])["category"], "NEGATIVE")

    def test_ni_analysis_is_not_used_for_superiority(self):
        a = [{"groupIds": TWO, "pValue": "0.001", "nonInferiorityType": "NON_INFERIORITY"}]
        r = run([self.counts(a, {"OG000": 26, "OG001": 25})], [judge()])
        self.assertEqual(r["per_outcome"][0]["comparisons"][0]["level"], "B")
        self.assertEqual(r["category"], "NEGATIVE")

    def test_analysis_without_p_or_ci_falls_back(self):
        a = [{"groupIds": TWO, "statisticalMethod": "ANCOVA"}]
        r = run([self.counts(a)], [judge()])
        self.assertEqual(r["per_outcome"][0]["comparisons"][0]["level"], "B")

    def test_upper_bound_with_bonferroni(self):
        groups = ["OG000", "OG001", "OG002"]
        om = make_outcome("COUNT_OF_PARTICIPANTS", groups, {"OG000": 30, "OG001": 30, "OG002": 20},
                          denoms={g: 50 for g in groups},
                          analyses=[{"groupIds": ["OG000", "OG002"], "pValue": "<0.05"},
                                    {"groupIds": ["OG001", "OG002"], "pValue": "<0.05"}])
        r = run([om], [judge(exp=("OG000", "OG001"), control="OG002")])
        self.assertEqual(r["per_outcome"][0]["m"], 2)
        self.assertEqual(r["category"], "NEGATIVE")   # bound 0.05 is above 0.025


class TestLevelB(unittest.TestCase):
    def test_fisher_counts(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 15}, denoms={"OG000": 50, "OG001": 50})
        r = run([om], [judge()])
        c = r["per_outcome"][0]["comparisons"][0]
        self.assertAlmostEqual(c["p"], stats.fisher_exact_two_sided(30, 20, 15, 35))
        self.assertEqual(c["table"], [[30, 20], [15, 35]])
        self.assertEqual(r["category"], "POSITIVE")

    def test_number_percent(self):
        om = make_outcome("NUMBER", TWO, {"OG000": 60.0, "OG001": 30.0}, denoms={"OG000": 50, "OG001": 50},
                          unit="percentage of participants")
        c = run([om], [judge()])["per_outcome"][0]["comparisons"][0]
        self.assertEqual(c["table"], [[30, 20], [15, 35]])

    def test_number_other_unit_unsupported(self):
        om = make_outcome("NUMBER", TWO, {"OG000": 6.0, "OG001": 3.0}, denoms={"OG000": 50, "OG001": 50},
                          unit="events per year")
        r = run([om], [])
        self.assertEqual((r["category"], r["reason"]), ("NOT_ASSESSABLE", "UNSUPPORTED_PARAM"))

    def test_mean_sd_and_se_agree(self):
        n = 40
        sd = make_outcome("MEAN", TWO, {"OG000": 5.0, "OG001": 4.0}, denoms={"OG000": n, "OG001": n},
                          dispersion="Standard Deviation", spreads={"OG000": 2.0, "OG001": 2.0})
        se = make_outcome("MEAN", TWO, {"OG000": 5.0, "OG001": 4.0}, denoms={"OG000": n, "OG001": n},
                          dispersion="Standard Error", spreads={"OG000": 2.0 / math.sqrt(n), "OG001": 2.0 / math.sqrt(n)})
        p_sd = run([sd], [judge()])["per_outcome"][0]["comparisons"][0]["p"]
        p_se = run([se], [judge()])["per_outcome"][0]["comparisons"][0]["p"]
        self.assertAlmostEqual(p_sd, p_se, places=12)
        # Hand route: t = 1 / sqrt(4/40 + 4/40), df = 78.
        self.assertAlmostEqual(p_sd, stats.t_two_sided_p(1 / math.sqrt(0.2), 78), places=12)

    def test_mean_ci_gives_sd(self):
        n = 40
        se = 2.0 / math.sqrt(n)
        om = make_outcome("MEAN", TWO, {"OG000": 5.0, "OG001": 4.0}, denoms={"OG000": n, "OG001": n},
                          dispersion="95% Confidence Interval",
                          limits={"OG000": (5 - 1.96 * se, 5 + 1.96 * se), "OG001": (4 - 1.96 * se, 4 + 1.96 * se)})
        p = run([om], [judge()])["per_outcome"][0]["comparisons"][0]["p"]
        self.assertAlmostEqual(p, stats.t_two_sided_p(1 / math.sqrt(0.2), 78), places=9)

    def test_lsm_z(self):
        om = make_outcome("LEAST_SQUARES_MEAN", TWO, {"OG000": 1.96, "OG001": 0.0},
                          dispersion="Standard Error", spreads={"OG000": 0.6, "OG001": 0.8})
        c = run([om], [judge()])["per_outcome"][0]["comparisons"][0]
        self.assertAlmostEqual(c["p"], 0.05, places=4)   # z = 1.96 / sqrt(0.36 + 0.64)
        self.assertEqual(c["test"], "z")

    def test_geometric_mean_log_scale(self):
        om = make_outcome("GEOMETRIC_MEAN", TWO, {"OG000": math.e, "OG001": 1.0},
                          dispersion="95% Confidence Interval",
                          limits={"OG000": (math.exp(1 - 1.96 * 0.5), math.exp(1 + 1.96 * 0.5)),
                                  "OG001": (math.exp(-1.96 * 0.5), math.exp(1.96 * 0.5))})
        c = run([om], [judge()])["per_outcome"][0]["comparisons"][0]
        self.assertAlmostEqual(c["z"], 1 / math.sqrt(0.5), places=9)   # log diff 1, se_log 0.5 each

    def test_median_unsupported(self):
        om = make_outcome("MEDIAN", TWO, {"OG000": 5, "OG001": 4}, dispersion="Inter-Quartile Range")
        r = run([om], [])
        self.assertEqual((r["category"], r["reason"]), ("NOT_ASSESSABLE", "UNSUPPORTED_PARAM"))

    def test_mean_without_dispersion(self):
        om = make_outcome("MEAN", TWO, {"OG000": 5, "OG001": 4}, denoms={"OG000": 9, "OG001": 9})
        self.assertEqual(run([om], [])["reason"], "NO_DISPERSION")

    def test_counts_without_denominators(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 5, "OG001": 4})
        self.assertEqual(run([om], [])["reason"], "NO_DENOMINATOR")

    def test_inconsistent_counts(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 60, "OG001": 4}, denoms={"OG000": 50, "OG001": 50})
        r = run([om], [judge()])
        self.assertEqual((r["category"], r["reason"]), ("NOT_ASSESSABLE", "DATA_INCONSISTENT"))

    def test_favorable_category(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": [30, 20], "OG001": [15, 35]},
                          denoms={"OG000": 50, "OG001": 50}, categories=["Responder", "Non-responder"])
        self.assertEqual(run([om], [judge(fav_cat=0, better=None)])["category"], "POSITIVE")
        self.assertEqual(run([om], [judge(fav_cat=1, better=None)])["category"], "HARMFUL")
        r = run([om], [judge(fav_cat=None, better=None)])
        self.assertEqual(r["reason"], "DIRECTION_UNCLEAR")


class TestCombination(unittest.TestCase):
    def three_groups(self, values):
        groups = ["OG000", "OG001", "OG002"]
        return make_outcome("COUNT_OF_PARTICIPANTS", groups, values, denoms={g: 60 for g in groups})

    def test_bonferroni_m2(self):
        # p between 0.025 and 0.05 for the first arm: positive alone, negative with m = 2.
        values = {"OG000": 32, "OG001": 20, "OG002": 20}
        p = stats.fisher_exact_two_sided(32, 28, 20, 40)
        self.assertTrue(0.025 < p < 0.05, p)
        r = run([self.three_groups(values)], [judge(exp=("OG000", "OG001"), control="OG002")])
        self.assertEqual((r["per_outcome"][0]["m"], r["category"]), (2, "NEGATIVE"))
        r1 = run([self.three_groups(values)], [judge(exp=("OG000",), control="OG002")])
        self.assertEqual(r1["category"], "POSITIVE")

    def test_conflicting(self):
        values = {"OG000": 50, "OG001": 5, "OG002": 25}
        r = run([self.three_groups(values)], [judge(exp=("OG000", "OG001"), control="OG002")])
        self.assertEqual(r["category"], "CONFLICTING")

    def test_ni_stratum(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 15}, denoms={"OG000": 50, "OG001": 50})
        self.assertEqual(run([om], [judge(ctype="NON_INFERIORITY")])["category"], "NI_OR_EQUIVALENCE")

    def test_no_control(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 15}, denoms={"OG000": 50, "OG001": 50})
        r = run([om], [judge(ctype="NO_CONTROL", control=None)])
        self.assertEqual((r["category"], r["reason"]), ("NOT_ASSESSABLE", "NO_CONTROL"))

    def test_significant_without_direction(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 15}, denoms={"OG000": 50, "OG001": 50})
        self.assertEqual(run([om], [judge(better=None)])["reason"], "DIRECTION_UNCLEAR")

    def test_not_significant_needs_no_direction(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 26, "OG001": 25}, denoms={"OG000": 50, "OG001": 50})
        self.assertEqual(run([om], [judge(better=None)])["category"], "NEGATIVE")


class TestPooledControls(unittest.TestCase):
    def test_pooled_counts(self):
        groups = ["OG000", "OG001", "OG002", "OG003"]
        om = make_outcome("COUNT_OF_PARTICIPANTS", groups, {"OG000": 20, "OG001": 5, "OG002": 18, "OG003": 7},
                          denoms={"OG000": 30, "OG001": 15, "OG002": 30, "OG003": 15})
        j = judge(exp=("OG000", "OG002"), control="OG001")
        j["j2"]["pooled_control_group_ids"] = ["OG003"]
        r = run([om], [j])
        tables = [c["table"] for c in r["per_outcome"][0]["comparisons"]]
        self.assertEqual(tables, [[[20, 10], [12, 18]], [[18, 12], [12, 18]]])   # control = 5+7 of 15+15

    def test_pool_mean_matches_concatenated_samples(self):
        import statistics
        a, b = [3.1, 4.7, 5.2, 6.0, 2.9], [7.4, 6.6, 8.1, 5.9]
        items = [{"mean": statistics.mean(s), "sd": statistics.stdev(s), "n": len(s)} for s in (a, b)]
        pooled = rule.pool("MEAN", items)
        self.assertAlmostEqual(pooled["mean"], statistics.mean(a + b), places=12)
        self.assertAlmostEqual(pooled["sd"], statistics.stdev(a + b), places=12)
        self.assertEqual(pooled["n"], 9)

    def test_pool_inverse_variance(self):
        pooled = rule.pool("LEAST_SQUARES_MEAN", [{"est": 2.0, "se": 0.4}, {"est": 2.0, "se": 0.4}])
        self.assertAlmostEqual(pooled["se"], 0.4 / math.sqrt(2), places=12)
        self.assertAlmostEqual(pooled["est"], 2.0, places=12)

    def test_single_control_unchanged(self):
        item = {"mean": 1.0, "sd": 2.0, "n": 5}
        self.assertIs(rule.pool("MEAN", [item]), item)


class TestRounds(unittest.TestCase):
    def test_second_round_outcomes(self):
        c = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 15}, denoms={"OG000": 50, "OG001": 50})
        rec = make_record([c, c, c, c, c])
        self.assertEqual(rule.outcomes_to_judge(rec, {0, 1, 2}), [3, 4])
        judged = [judge(index=i, ctype="NO_CONTROL", control=None) for i in range(3)]
        r = rule.evaluate_trial(rec, {"outcomes": judged})
        self.assertEqual((r["category"], r["outcome_index"]), ("NEEDS_JUDGMENT", 3))


def judge7(index, kind, **kw):
    j = judge(index=index, **kw)
    j["j7"] = {"outcome_type": kind}
    return j


def run13(outcomes, judgments):
    return rule.evaluate_trial(make_record(outcomes), {"schema_version": "1.3", "outcomes": judgments})


class TestEfficacyOnly(unittest.TestCase):
    """Sensitivity S8 (amendment v1.2 j)."""
    def pos(self):
        return make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 40, "OG001": 5}, denoms={"OG000": 50, "OG001": 50})

    def neg(self):
        return make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 26, "OG001": 25}, denoms={"OG000": 50, "OG001": 50})

    def test_skips_non_efficacy_outcome(self):
        r = run13([self.pos(), self.neg()], [judge7(0, "FEASIBILITY"), judge7(1, "EFFICACY")])
        self.assertEqual((r["category"], r["outcome_index"]), ("POSITIVE", 0))          # main rule unchanged
        self.assertEqual(r["efficacy_only"], {"category": "NEGATIVE", "reason": None, "outcome_index": 1})

    def test_no_efficacy_outcome(self):
        r = run13([self.pos()], [judge7(0, "SAFETY")])
        self.assertEqual(r["efficacy_only"]["reason"], "NO_EFFICACY_OUTCOME")

    def test_efficacy_but_not_assessable(self):
        r = run13([self.pos()], [judge7(0, "EFFICACY", ctype="NO_CONTROL", control=None)])
        self.assertEqual(r["efficacy_only"]["reason"], "NO_ASSESSABLE_EFFICACY_OUTCOME")

    def test_needs_next_round_for_s8_only(self):
        r = run13([self.pos(), self.neg()], [judge7(0, "PHARMACOKINETIC")])
        self.assertEqual(r["category"], "POSITIVE")
        self.assertEqual(r["efficacy_only"]["category"], "NEEDS_JUDGMENT")
        judgment = {"schema_version": "1.3", "outcomes": [judge7(0, "PHARMACOKINETIC")]}
        self.assertEqual(rule.next_round_outcomes(make_record([self.pos(), self.neg()]), judgment), [1])

    def test_settled_needs_no_round(self):
        judgment = {"schema_version": "1.3", "outcomes": [judge7(0, "EFFICACY")]}
        self.assertEqual(rule.next_round_outcomes(make_record([self.pos(), self.neg()]), judgment), [])

    def test_schema_12_has_no_s8(self):
        r = run([self.pos()], [judge()])
        self.assertIsNone(r["efficacy_only"])

    def test_no_testable_outcome_keeps_data_reason(self):
        median = make_outcome("MEDIAN", TWO, {"OG000": 5, "OG001": 4})
        r = run13([median], [])
        self.assertEqual(r["efficacy_only"]["reason"], "UNSUPPORTED_PARAM")

    def test_single_arm_copies_reason(self):
        r = rule.evaluate_trial(make_record([self.pos()], n_arms=1), {"schema_version": "1.3", "outcomes": []})
        self.assertEqual(r["efficacy_only"]["reason"], "SINGLE_ARM")


class TestClassChoice(unittest.TestCase):
    def two_classes(self):
        om = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 15}, denoms={"OG000": 50, "OG001": 50})
        later = {"categories": [{"measurements": [{"groupId": "OG000", "value": "26"}, {"groupId": "OG001", "value": "25"}]}]}
        om["classes"].append(later)
        return om

    def test_default_is_first_class(self):
        self.assertEqual(run([self.two_classes()], [judge()])["category"], "POSITIVE")

    def test_j5_picks_class(self):
        self.assertEqual(run([self.two_classes()], [judge(class_index=1)])["category"], "NEGATIVE")


class TestOutcomeSelection(unittest.TestCase):
    def test_first_assessable_and_strict_first(self):
        median = make_outcome("MEDIAN", TWO, {"OG000": 5, "OG001": 4})
        counts = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 15}, denoms={"OG000": 50, "OG001": 50})
        r = run([median, counts], [judge(index=1)])
        self.assertEqual((r["category"], r["outcome_index"]), ("POSITIVE", 1))
        self.assertEqual(r["strict_first"], {"category": "NOT_ASSESSABLE", "reason": "UNSUPPORTED_PARAM"})

    def test_stops_at_first_assessable(self):
        a = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 26, "OG001": 25}, denoms={"OG000": 50, "OG001": 50})
        b = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 40, "OG001": 5}, denoms={"OG000": 50, "OG001": 50})
        r = run([a, b], [judge(index=0), judge(index=1)])
        self.assertEqual((r["category"], r["outcome_index"]), ("NEGATIVE", 0))

    def test_judgment_makes_first_unassessable(self):
        a = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 26, "OG001": 25}, denoms={"OG000": 50, "OG001": 50})
        b = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 40, "OG001": 5}, denoms={"OG000": 50, "OG001": 50})
        r = run([a, b], [judge(index=0, ctype="NO_CONTROL", control=None), judge(index=1)])
        self.assertEqual((r["category"], r["outcome_index"]), ("POSITIVE", 1))

    def test_outcomes_to_judge_skips_ineligible(self):
        median = make_outcome("MEDIAN", TWO, {"OG000": 5, "OG001": 4})
        counts = make_outcome("COUNT_OF_PARTICIPANTS", TWO, {"OG000": 30, "OG001": 15}, denoms={"OG000": 50, "OG001": 50})
        self.assertEqual(rule.outcomes_to_judge(make_record([median, counts, counts, counts, counts])), [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
