"""Unit tests for scripts/extract.py (masking, outcome blinding) and scripts/verify.py."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import agreement  # noqa: E402
import extract as ex  # noqa: E402
import verify  # noqa: E402

OUTCOME = "resultsSection.outcomeMeasuresModule.outcomeMeasures[0]"


def record():
    return {
        "protocolSection": {
            "identificationModule": {"nctId": "NCT00000002", "briefTitle": "Zorbatinib (ZB-101) Versus Placebo in Gout"},
            "statusModule": {"overallStatus": "COMPLETED", "whyStopped": "Sponsor stopped zorbatinib development"},
            "conditionsModule": {"conditions": ["Gout"]},
            "armsInterventionsModule": {
                "armGroups": [
                    {"label": "Zorbatinib 5 mg", "type": "EXPERIMENTAL", "interventionNames": ["Drug: Zorbatinib"]},
                    {"label": "Placebo", "type": "PLACEBO_COMPARATOR", "interventionNames": ["Drug: Placebo"]},
                ],
                "interventions": [{"type": "DRUG", "name": "Zorbatinib", "otherNames": ["ZB-101"]},
                                  {"type": "DRUG", "name": "Placebo"}],
            },
        },
        "resultsSection": {"outcomeMeasuresModule": {"outcomeMeasures": [{
            "type": "PRIMARY", "title": "Participants With Flare at Week 12", "paramType": "COUNT_OF_PARTICIPANTS",
            "unitOfMeasure": "Participants", "timeFrame": "Week 12",
            "groups": [{"id": "OG000", "title": "ZB-101 5 mg"}, {"id": "OG001", "title": "Placebo"}],
            "denoms": [{"units": "Participants", "counts": [{"groupId": "OG000", "value": "50"},
                                                            {"groupId": "OG001", "value": "50"}]}],
            "classes": [{"categories": [{"measurements": [{"groupId": "OG000", "value": "7777"},
                                                          {"groupId": "OG001", "value": "8888"}]}]}],
            "analyses": [{"groupIds": ["OG000", "OG001"], "pValue": "0.0123", "paramValue": "0.4567",
                          "pValueComment": "One-sided test at level 0.025", "nonInferiorityType": "SUPERIORITY"}],
        }]}},
    }


def good_judgment():
    q = lambda path, quote: {"path": path, "quote": quote}
    return {
        "nct_id": "NCT00000002", "agent": "A", "model": "test",
        "j1": {"category": "BUSINESS_FUNDING", "subtype": "EXPLICIT_BUSINESS",
               "evidence": q("protocolSection.statusModule.whyStopped", "Sponsor stopped [INTERVENTION_1] development")},
        "outcomes": [{
            "outcome_index": 0,
            "j2": {"experimental_group_ids": ["OG000"], "control_group_id": "OG001",
                   "evidence": [q(f"{OUTCOME}.groups[1].title", "Placebo")]},
            "j3": {"comparison_type": "SUPERIORITY", "evidence": q(f"{OUTCOME}.analyses[0].nonInferiorityType", "SUPERIORITY")},
            "j4": {"better": "LOWER", "favorable_category_index": None, "evidence": q(f"{OUTCOME}.title", "With Flare")},
            "j5": {"class_index": None, "evidence": None},
            "j6": [{"analysis_index": 0, "one_sided": True, "evidence": q(f"{OUTCOME}.analyses[0].pValueComment", "One-sided")}],
        }],
    }


class TestExtract(unittest.TestCase):
    def setUp(self):
        self.text, self.terms, self.leaks = ex.build_extract(record())

    def test_names_masked_everywhere(self):
        low = self.text.lower()
        self.assertNotIn("zorbatinib", low)
        self.assertNotIn("zb-101", low)
        self.assertIn("[INTERVENTION_1] ([INTERVENTION_1]) Versus Placebo in Gout", self.text)
        self.assertIn('["Drug: [INTERVENTION_1]"]', self.text)   # list values are masked too
        self.assertIn("Placebo", self.text)
        self.assertEqual(self.leaks, [])

    def test_outcome_blind(self):
        for secret in ("7777", "8888", "0.0123", "0.4567", '"50"'):
            self.assertNotIn(secret, self.text)
        self.assertIn("One-sided test at level #.###", self.text)   # digits in comments redacted

    def test_judge_header(self):
        self.assertTrue(self.text.startswith("#judge_outcomes\t[0]\n"))

    def test_resolve(self):
        self.assertEqual(ex.resolve(record(), f"{OUTCOME}.groups[1].id"), "OG001")
        with self.assertRaises(KeyError):
            ex.resolve(record(), f"{OUTCOME}.nope")
        with self.assertRaises(IndexError):
            ex.resolve(record(), f"{OUTCOME}.groups[9].id")


class TestMaskingEdges(unittest.TestCase):
    def mask(self, text, names):
        rec = {"protocolSection": {"armsInterventionsModule": {"interventions": [{"name": n} for n in names]}}}
        terms = ex.mask_terms(rec)
        return ex.mask_text(text, terms)

    def test_dose_right_after_name(self):
        self.assertEqual(self.mask("Erlotinib150 mg/day", ["Erlotinib"]), "[INTERVENTION_1]150 mg/day")

    def test_spacing_variants(self):
        self.assertEqual(self.mask("use OptifreeReplenish solution", ["Optifree Replenish"]),
                         "use [INTERVENTION_1] solution")
        self.assertEqual(self.mask("ABT 199 and ABT-199", ["ABT-199"]), "[INTERVENTION_1] and [INTERVENTION_1]")

    def test_no_match_inside_words(self):
        self.assertEqual(self.mask("Tocilizumabs and pretocilizumab", ["Tocilizumab"]),
                         "Tocilizumabs and pretocilizumab")


class TestVerify(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.extract_path = pathlib.Path(self.dir.name) / "NCT00000002.txt"
        self.extract_path.write_text(ex.build_extract(record())[0])

    def tearDown(self):
        self.dir.cleanup()

    def errors(self, judgment):
        return verify.verify_judgment(judgment, record(), self.extract_path)

    def test_good_judgment_passes(self):
        self.assertEqual(self.errors(good_judgment()), [])

    def test_unmasked_quote_fails(self):
        j = good_judgment()
        j["j1"]["evidence"]["quote"] = "Sponsor stopped zorbatinib development"
        self.assertTrue(any("quote not found" in e for e in self.errors(j)))

    def test_hidden_path_fails(self):
        j = good_judgment()
        j["outcomes"][0]["j3"]["evidence"] = {"path": f"{OUTCOME}.analyses[0].pValue", "quote": "0.0123"}
        self.assertTrue(any("not shown in the extract" in e for e in self.errors(j)))

    def test_unknown_group_fails(self):
        j = good_judgment()
        j["outcomes"][0]["j2"]["control_group_id"] = "OG007"
        self.assertTrue(any("unknown group ids" in e for e in self.errors(j)))

    def test_missing_outcome_fails(self):
        j = good_judgment()
        j["outcomes"] = []
        self.assertTrue(any("extract asks for [0]" in e for e in self.errors(j)))

    def test_bad_enum_fails(self):
        j = good_judgment()
        j["j1"]["category"] = "BUSINESS"
        j["outcomes"][0]["j4"]["better"] = "UP"
        errs = self.errors(j)
        self.assertTrue(any("j1.category invalid" in e for e in errs))
        self.assertTrue(any("invalid better" in e for e in errs))

    def test_pooled_controls_checked(self):
        j = good_judgment()
        j["outcomes"][0]["j2"]["pooled_control_group_ids"] = ["OG005"]
        self.assertTrue(any("unknown group ids" in e for e in self.errors(j)))
        j["outcomes"][0]["j2"]["pooled_control_group_ids"] = ["OG000"]
        self.assertTrue(any("also the control or experimental" in e for e in self.errors(j)))

    def test_quote_checked_against_extract_file(self):
        # If the extract file differs from today's masking, the file the agent read decides.
        text = self.extract_path.read_text().replace("Sponsor stopped [INTERVENTION_1] development",
                                                     "Sponsor stopped OLDMASK development")
        self.extract_path.write_text(text)
        j = good_judgment()
        j["j1"]["evidence"]["quote"] = "Sponsor stopped OLDMASK development"
        self.assertEqual(self.errors(j), [])

    def test_merged_rounds_need_all_extracts(self):
        import copy
        rec = record()
        oms = rec["resultsSection"]["outcomeMeasuresModule"]["outcomeMeasures"]
        oms.append(copy.deepcopy(oms[0]))
        r1 = pathlib.Path(self.dir.name) / "X.txt"
        r2 = pathlib.Path(self.dir.name) / "X.r2.txt"
        r1.write_text(ex.build_extract(rec, include=[0])[0])
        r2.write_text(ex.build_extract(rec, include=[1])[0])
        j = good_judgment()
        second = copy.deepcopy(j["outcomes"][0])
        second["outcome_index"] = 1
        for ev in [second["j3"]["evidence"], second["j4"]["evidence"], second["j6"][0]["evidence"]] + second["j2"]["evidence"]:
            ev["path"] = ev["path"].replace("outcomeMeasures[0]", "outcomeMeasures[1]")
        j["outcomes"].append(second)
        self.assertEqual(verify.verify_judgment(j, rec, [r1, r2]), [])
        self.assertTrue(verify.verify_judgment(j, rec, [r1]))

    def test_schema_13_requires_j7(self):
        j = good_judgment()
        j["schema_version"] = "1.3"
        self.assertTrue(any("j7: invalid outcome_type" in e for e in self.errors(j)))
        j["outcomes"][0]["j7"] = {"outcome_type": "EFFICACY",
                                  "evidence": {"path": f"{OUTCOME}.title", "quote": "Participants With Flare"}}
        self.assertEqual(self.errors(j), [])
        j["outcomes"][0]["j7"]["outcome_type"] = "BENEFIT"
        self.assertTrue(any("invalid outcome_type" in e for e in self.errors(j)))
        j["outcomes"][0]["j7"] = {"outcome_type": "SAFETY", "evidence": None}
        self.assertTrue(any("j7: evidence missing" in e for e in self.errors(j)))

    def test_unknown_schema_version(self):
        j = good_judgment()
        j["schema_version"] = "2.0"
        self.assertTrue(any("unknown schema_version" in e for e in self.errors(j)))

    def test_list_quote_passes(self):
        j = good_judgment()
        j["outcomes"][0]["j2"]["evidence"].append(
            {"path": "protocolSection.armsInterventionsModule.armGroups[1].interventionNames", "quote": "Drug: Placebo"})
        self.assertEqual(self.errors(j), [])


class TestAgreement(unittest.TestCase):
    def test_kappa_hand_computed(self):
        # po = 3/4; marginals A: a2 b2, B: a1 b3 -> pe = (2*1 + 2*3) / 16 = 1/2 -> kappa = 1/2.
        po, kappa = agreement.cohen_kappa([("a", "a"), ("a", "b"), ("b", "b"), ("b", "b")])
        self.assertAlmostEqual(po, 0.75)
        self.assertAlmostEqual(kappa, 0.5)

    def test_kappa_undefined_when_one_label(self):
        self.assertEqual(agreement.cohen_kappa([("x", "x"), ("x", "x")]), (1.0, None))

    def test_j7_label(self):
        j = good_judgment()
        j["outcomes"][0]["j7"] = {"outcome_type": "SAFETY"}
        self.assertEqual(agreement.labels(j)["J7@0"], "SAFETY")
        self.assertNotIn("J7@0", agreement.labels(good_judgment()))

    def test_labels(self):
        lab = agreement.labels(good_judgment())
        self.assertEqual(lab["J2@0"], ("OG001", ("OG000",), ()))
        self.assertEqual(lab["J6@0"], ((0, True),))


if __name__ == "__main__":
    unittest.main()
