"""Unit tests for the phase 1b pilot helper scripts."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import cost_projection  # noqa: E402
import j1_strings  # noqa: E402
import leak_check  # noqa: E402
import sample_handcheck  # noqa: E402
import subagent_usage  # noqa: E402


class HandCheckTest(unittest.TestCase):
    def test_deterministic_subset(self):
        ids = [f"NCT{i:08d}" for i in range(30)]
        a, b = sample_handcheck.draw(ids), sample_handcheck.draw(ids)
        self.assertEqual(a, b)
        self.assertEqual(len(set(a)), 10)
        self.assertNotEqual(a, sample_handcheck.draw(ids, seed=1))


class LeakCheckTest(unittest.TestCase):
    def record(self):
        return {"protocolSection": {"armsInterventionsModule": {"interventions": [
            {"name": "Zorbatinib", "otherNames": ["ZB-101"]}, {"name": "Placebo"}]}}}

    def test_finds_plural_and_spacing_forms(self):
        self.assertEqual(leak_check.registry_hits(self.record(), "two Zorbatinibs given"), ["zorbatinib"])
        self.assertEqual(leak_check.registry_hits(self.record(), "ZB 101 arm"), ["zb-101"])

    def test_no_match_across_words_or_inside_placeholders(self):
        self.assertEqual(leak_check.registry_hits(self.record(), "[INTERVENTION_1] versus placebo"), [])
        rec = {"protocolSection": {"armsInterventionsModule": {"interventions": [{"name": "Etop"}]}}}
        self.assertEqual(leak_check.registry_hits(rec, "at the top of the scale"), [])


class J1StringsTest(unittest.TestCase):
    def item(self, cat, sub, quote, path="whyStopped"):
        return {"nct_id": "NCT00000001",
                "j1": {"category": cat, "subtype": sub, "evidence": {"path": path, "quote": quote}}}

    def test_valid_item(self):
        self.assertEqual(j1_strings.check_item(self.item("BUSINESS_FUNDING", "FUNDING", "funding ended"),
                                               "The grant funding ended in 2019"), [])

    def test_errors(self):
        s = "Slow accrual"
        self.assertTrue(j1_strings.check_item(self.item("ENROLLMENT", None, "slow accrual"), s))  # case
        self.assertTrue(j1_strings.check_item(self.item("ENROLLMENT", "FUNDING", "Slow accrual"), s))
        self.assertTrue(j1_strings.check_item(self.item("SLOW", None, "Slow accrual"), s))
        self.assertTrue(j1_strings.check_item(self.item("ENROLLMENT", None, "Slow", path="x"), s))
        unclear = {"j1": {"category": "UNCLEAR", "subtype": None, "evidence": None}}
        self.assertEqual(j1_strings.check_item(unclear, s), [])
        missing = {"j1": {"category": "OTHER", "subtype": None, "evidence": None}}
        self.assertTrue(j1_strings.check_item(missing, s))

    def test_agree_and_final_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            csv_path = d / "sample.csv"
            csv_path.write_text("nct_id,keyword_stratum,why_stopped\nNCT00000002,ENROLLMENT,Slow accrual\n"
                                "NCT00000001,BUSINESS_FUNDING,Funding ended\n")
            j1_strings.cmd_build(csv_path, d / "in", 1)
            for name in ("A", "B", "ADJ"):
                (d / name).mkdir()
            a = {"agent": "A", "items": [
                {"nct_id": "NCT00000001", "j1": {"category": "BUSINESS_FUNDING", "subtype": "FUNDING",
                                                 "evidence": {"path": "whyStopped", "quote": "Funding ended"}}},
                {"nct_id": "NCT00000002", "j1": {"category": "ENROLLMENT", "subtype": None,
                                                 "evidence": {"path": "whyStopped", "quote": "Slow accrual"}}}]}
            b = json.loads(json.dumps(a))
            b["items"][1]["j1"]["category"] = "OTHER"
            (d / "A" / "batch1.json").write_text(json.dumps(a))
            (d / "B" / "batch1.json").write_text(json.dumps(b))
            j1_strings.cmd_agree(d / "in", d / "A", d / "B", d / "agree.json")
            agree = json.loads((d / "agree.json").read_text())
            self.assertEqual(list(agree["disagreements"]), ["NCT00000002"])
            adj = {"agent": "ADJUDICATOR", "items": [b["items"][1]]}
            (d / "ADJ" / "adj.json").write_text(json.dumps(adj))
            j1_strings.cmd_final(csv_path, d / "in", d / "A", d / "B", d / "ADJ", d / "agree.json", d / "final.json")
            final = json.loads((d / "final.json").read_text())
            self.assertEqual(final["final"]["NCT00000002"]["category"], "OTHER")
            self.assertEqual(final["adjudicator_sides_with_per_field"], {"B": 1})
            self.assertEqual(final["verification_errors"], {})


class UsageTest(unittest.TestCase):
    def test_dedupes_messages_and_audits(self):
        msg = lambda content, usage: json.dumps({"type": "assistant", "message": {
            "id": "msg_1", "model": "claude-sonnet-5-5", "content": content, "usage": usage}})
        usage = {"input_tokens": 1, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 50,
                 "output_tokens": 10, "cache_creation": {"ephemeral_1h_input_tokens": 40}}
        lines = [msg([{"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "/ok/a.txt"}}], usage),
                 msg([{"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "/data/raw/x.json"}}],
                     usage)]
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "t.jsonl"
            p.write_text("\n".join(lines) + "\n")
            s = subagent_usage.summarize(p, ["/ok/*"])
        self.assertEqual(s["tokens"], {"input": 1, "cache_creation": 100, "cache_read": 50, "output": 10})
        self.assertEqual(s["cache_creation_1h"], 40)
        self.assertEqual(s["tool_calls"], 2)
        self.assertEqual(s["violations"], ["Read /data/raw/x.json"])

    def test_bash_audit(self):
        allow = ["/ok/*"]
        ok = [("Bash", "grep -F 'a b' /ok/x.txt")]
        bad = [("Bash", "cat /ok/x.txt"), ("Bash", "grep -F a /data/raw/x.json"), ("Bash", "grep -F a /ok/x | sh")]
        self.assertEqual(subagent_usage.violations(ok, allow), [])
        self.assertEqual(len(subagent_usage.violations(bad, allow)), 3)
        forms = [("Bash", "cd /ok; grep -F -n -o 'x; y' x.txt; grep -F -n z x.txt"),
                 ("Bash", "F=/ok/in.txt\ngrep -F -n -o -e 'a' -e 'b' $F; grep -F -o -e 'c' ${F}"),
                 ("Bash", "grep -Fno -e 'a' -e 'b' /ok/in.txt")]
        self.assertEqual(subagent_usage.violations(forms, allow), [])
        bad_forms = [("Bash", "cd /data; grep -F x raw.json"), ("Bash", "cd /ok; grep -F x ../data/raw.json"),
                     ("Bash", "F=/data/raw.json; grep -F -e x $F"), ("Bash", "grep -F x /ok/a.txt > /ok/b.txt"),
                     ("Bash", "grep x /ok/a.txt"), ("Bash", "cd /ok && cat a.txt")]
        self.assertEqual(len(subagent_usage.violations(bad_forms, allow)), len(bad_forms))


class ExtractEmptyRoundTest(unittest.TestCase):
    def test_round_with_no_trials_does_not_crash(self):
        import extract
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "ids.txt").write_text("")
            argv = sys.argv
            sys.argv = ["extract.py", str(d), str(d / "ids.txt"), str(d / "out"), "--round", "3", "--prior", str(d)]
            try:
                extract.main()
            finally:
                sys.argv = argv
            self.assertEqual(json.loads((d / "out" / "_extract_report.r3.json").read_text()), {})


class CostTest(unittest.TestCase):
    def test_cost_formula(self):
        # 1M input + 1M 5-minute write + 1M 1-hour write + 1M read + 1M output, Sonnet 5.5
        usd = cost_projection.cost("claude-sonnet-5-5", 1e6, 2e6, 1e6, 1e6, 1e6)
        self.assertAlmostEqual(usd, 2.0 + 2.5 + 4.0 + 0.2 + 10.0)


if __name__ == "__main__":
    unittest.main()
