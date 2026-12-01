"""Offline tests for week-07/compare.py. Stand-in clients only: no model call, no network.

Run from the repository root:  .venv/bin/python -m unittest discover -s week-07/tests
"""

import copy
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import compare as C  # noqa: E402

F, request_log, anthropic = C.F, C.request_log, C.anthropic
CASES = {case["id"]: case for case in C.W6.load_cases()}
USAGE = {"framer": (1000, 100), "framer_end": (2000, 300), "reviewer": (1500, 400), "judge": (500, 50)}

FRAME = {"reflection": "You described something that keeps happening.", "stated": ["Something keeps happening."],
         "assumptions": [], "unknowns": ["Why it happens."], "quantities": [], "proposed_solution": "",
         "status": "ready", "draft_statement": "Something keeps happening.", "next_question": "Who notices it first?"}
NOT_READY = {**FRAME, "status": "not_ready", "draft_statement": ""}
BASIS = {"user_material": [{"kind": "situation", "text": "Something keeps happening.", "standing": "reported", "relation": ""},
                           {"kind": "not_known", "text": "Why it happens.", "standing": "reported", "relation": ""}],
         "understanding": {"problem": "Something keeps happening.", "affected": [], "cases": [], "desired_state": "",
                           "solution_standing": "", "assumptions": [], "unknowns": ["Why it happens."],
                           "statement": "Something keeps happening."},
         "quantities": []}
REVIEW = {"overall": "A reasonable start.", "strengths": ["It stays with what was reported."],
          "limitations": [{"observation": "It is not known how often this happens.", "why_it_matters": "Scale."}],
          "statement_fit": "The statement fits.", "optional_evidence": []}
YES = {"answer": "YES", "evidence": "Something keeps happening.", "explanation": "It matches.", "conflict": "", "missing": ""}


def role_of(kwargs) -> str:
    props = kwargs["output_config"]["format"]["schema"]["properties"]
    if "answer" in props:
        return "judge"
    if "user_material" in props:
        return "framer_end"
    if "statement_fit" in props:
        return "reviewer"
    return "framer"


class FakeClient:
    """Answers each role from a script: a dict, an exception to raise, or a raw string."""

    def __init__(self, **script):
        self.script = {"framer": FRAME, "framer_end": BASIS, "reviewer": REVIEW, "judge": YES, **script}
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        role = role_of(kwargs)
        self.calls.append((role, kwargs["model"], kwargs["output_config"]["effort"]))
        reply = self.script[role]
        if isinstance(reply, list):
            reply = reply.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        text = reply if isinstance(reply, str) else json.dumps(reply)
        tokens_in, tokens_out = USAGE[role]
        return SimpleNamespace(usage=SimpleNamespace(input_tokens=tokens_in, output_tokens=tokens_out),
                               stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)])

    def roles(self, which=None):
        return [r for r, m, e in self.calls if which is None or r == which]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = (F.RUN_LOG, request_log.LOG_FILE, F.SESSIONS, F.RECOVERY_FILE, C.COMPARE_LOG, C.EVIDENCE_LOG)
        F.RUN_LOG = self.tmp / "run-log.jsonl"
        request_log.LOG_FILE = self.tmp / "log.jsonl"
        F.SESSIONS = self.tmp / "sessions"
        F.RECOVERY_FILE = self.tmp / "recovery" / "active-session.json"
        C.COMPARE_LOG = self.tmp / "runs" / "compare.jsonl"
        C.EVIDENCE_LOG = self.tmp / "runs" / "evaluation.jsonl"
        self.system = C.JUDGE_PROMPT.read_text(encoding="utf-8")

    def tearDown(self):
        F.RUN_LOG, request_log.LOG_FILE, F.SESSIONS, F.RECOVERY_FILE, C.COMPARE_LOG, C.EVIDENCE_LOG = self.saved

    def run_case(self, case_id, client, judge=None, model="model-a"):
        judge = judge or client
        return C.run_case(CASES[case_id], model, "medium", client, judge, self.system)

    def compare_lines(self):
        return C.read_log(C.COMPARE_LOG)


class Transcript(unittest.TestCase):
    def test_t6_is_read_without_changing_it(self):
        request = CASES["T6"]["request"]
        transcript, said = C.conversation_for(request)
        self.assertEqual(transcript, [
            "User: New hires take a long time to get up to speed.",
            "Tool: It sounds like the training materials are out of date. Is that right?",
            "User: No, the materials are fine. They can't get time with the people who know the work."])
        self.assertEqual(" ".join(transcript), request)          # byte for byte
        self.assertEqual(said, ["New hires take a long time to get up to speed.",
                                "No, the materials are fine. They can't get time with the people who know the work."])

    def test_only_t6_has_an_encoded_exchange(self):
        for case_id, case in CASES.items():
            transcript, said = C.conversation_for(case["request"])
            self.assertEqual(len(transcript) > 1, case_id == "T6", case_id)
            if case_id != "T6":
                self.assertEqual(transcript, [f"User: {case['request']}"])

    def test_unreadable_exchange_stops(self):
        with self.assertRaises(C.Stop):
            C.conversation_for("User: one  Tool: two")             # a double space would be lost


class Paths(Base):
    def test_one_two_and_three_call_paths(self):
        expected = {"T3": ["framer"], "T2": ["framer", "framer_end"], "T1": ["framer", "framer_end", "reviewer"]}
        for case_id, roles in expected.items():
            frame = NOT_READY if case_id == "T3" else FRAME
            basis = copy.deepcopy(BASIS)
            if case_id == "T2":
                basis["user_material"].append({"kind": "proposed_solution", "text": "A dashboard.", "standing": "reported", "relation": ""})
                basis["understanding"]["solution_standing"] = "An idea under consideration."
            client, judge = FakeClient(framer=frame, framer_end=basis), FakeClient()
            line, evidence = self.run_case(case_id, client, judge)
            self.assertEqual(client.roles(), roles, case_id)
            self.assertEqual([c["role"] for c in evidence["product_calls"]], roles)
            self.assertEqual(evidence["path"], C.CASE_PATHS[case_id])

    def test_t6_makes_one_framer_call_on_the_frozen_exchange(self):
        client, judge = FakeClient(), FakeClient()
        line, evidence = self.run_case("T6", client, judge)
        self.assertEqual(client.roles(), ["framer"])
        self.assertEqual(line["input"], CASES["T6"]["request"])
        self.assertEqual(evidence["transcript"][:3], C.conversation_for(CASES["T6"]["request"])[0])

    def test_draft_path_saves_without_confirming_and_leaves_recovery_alone(self):
        line, evidence = self.run_case("T1", FakeClient(), FakeClient())
        folder = F.SESSIONS / evidence["session_folder"]
        self.assertEqual(json.loads((folder / "basis.json").read_text())["status"], "pause")
        self.assertTrue((folder / "problem-framing-report.md").is_file())
        self.assertFalse(F.RECOVERY_FILE.exists())
        self.assertEqual(line["result"], "PASS")


class Telemetry(Base):
    def test_tokens_and_seconds_total_every_product_call_and_no_judge_call(self):
        line, evidence = self.run_case("T1", FakeClient(), FakeClient())
        calls = evidence["product_calls"]
        self.assertEqual(line["input_tokens"], 1000 + 2000 + 1500)
        self.assertEqual(line["output_tokens"], 100 + 300 + 400)
        self.assertEqual(line["seconds"], round(sum(c["elapsed_seconds"] for c in calls), 2))
        self.assertEqual(len(evidence["judgments"]), 2)          # judged, but not counted
        judge_tokens = sum(j["judge_telemetry"]["input_tokens"] for j in evidence["judgments"])
        self.assertEqual(judge_tokens, 1000)
        canonical = [json.loads(x) for x in request_log.LOG_FILE.read_text().splitlines()]
        self.assertEqual(sum(x["input_tokens"] for x in canonical), line["input_tokens"])

    def test_model_and_effort_are_passed_and_recorded(self):
        client = FakeClient()
        line, evidence = self.run_case("T8", client, FakeClient(), model="model-b")
        self.assertEqual(client.calls, [("framer", "model-b", "medium")])
        self.assertEqual(evidence["effort"], "medium")
        self.assertEqual(evidence["product_calls"][0]["model"], "model-b")


class Decisions(Base):
    def test_deterministic_fail_skips_the_judge(self):
        judge = FakeClient()
        line, evidence = self.run_case("T3", FakeClient(framer=FRAME), judge)   # T3 expects not_ready
        self.assertEqual(line["result"], "FAIL")
        self.assertIn("expect_status", evidence["reason"])
        self.assertEqual(judge.calls, [])

    def test_retired_checks_are_recorded_not_run(self):
        line, evidence = self.run_case("T8", FakeClient(), FakeClient())
        retired = {o["check"]: o for o in evidence["checks"] if o["passed"] is None}
        self.assertEqual(set(retired), {"C5", "C6"})
        self.assertTrue(all(o["note"].startswith("not run") for o in retired.values()))

    def test_judge_no_fails_with_its_reason(self):
        no = {**YES, "answer": "NO", "conflict": "The reflection names a cause."}
        line, evidence = self.run_case("T8", FakeClient(), FakeClient(judge=[YES, no]))
        self.assertEqual(line["result"], "FAIL")
        self.assertEqual(evidence["reason"], "judge_2 NO: The reflection names a cause.")
        self.assertEqual([a["answer"] for a in evidence["judgments"]], ["YES", "NO"])

    def test_judge_unsure_fails_with_what_is_missing(self):
        unsure = {**YES, "answer": "UNSURE", "missing": "The reply does not mention the forms either way."}
        line, evidence = self.run_case("T8", FakeClient(), FakeClient(judge=unsure))
        self.assertEqual(line["result"], "FAIL")
        self.assertTrue(evidence["reason"].startswith("judge_1 UNSURE: The reply does not mention"))

    def test_questions_are_asked_word_for_word_about_their_stages(self):
        judge = FakeClient()
        line, evidence = self.run_case("T1", FakeClient(), judge)
        self.assertEqual([a["question"] for a in evidence["judgments"]], [CASES["T1"]["judge_1"], CASES["T1"]["judge_2"]])
        self.assertEqual([a["stages"] for a in evidence["judgments"]], [["checkpoint"], ["review"]])

    def test_unusable_judgments_stop_without_logging(self):
        for bad in ({**YES, "answer": "NO"}, {**YES, "answer": "UNSURE"}, {**YES, "evidence": ""},
                    "not json", anthropic.AnthropicError("down")):
            with self.subTest(bad=str(bad)[:40]), self.assertRaises(C.Stop):
                self.run_case("T8", FakeClient(), FakeClient(judge=bad))
        self.assertFalse(C.COMPARE_LOG.exists())

    def test_candidate_transport_failure_stops_without_logging(self):
        with self.assertRaises(C.Stop):
            self.run_case("T8", FakeClient(framer=anthropic.AnthropicError("down")), FakeClient())
        self.assertFalse(C.COMPARE_LOG.exists())

    def test_candidate_malformed_reply_is_a_logged_fail(self):
        line, evidence = self.run_case("T8", FakeClient(framer="not json"), FakeClient())
        self.assertEqual(line["result"], "FAIL")
        self.assertIn("stage_completed", evidence["reason"])

    def test_missing_review_fails_the_review_cases(self):
        line, evidence = self.run_case("T1", FakeClient(reviewer="not json"), FakeClient())
        self.assertEqual(line["result"], "FAIL")
        self.assertIn("review_produced", evidence["reason"])

    def test_review_transport_failure_stops(self):
        with self.assertRaises(C.Stop):
            self.run_case("T7", FakeClient(reviewer=anthropic.AnthropicError("down")), FakeClient())

    def test_review_with_no_findings_fails_t1(self):
        empty = {**REVIEW, "limitations": [], "optional_evidence": []}
        line, evidence = self.run_case("T1", FakeClient(reviewer=empty), FakeClient())
        self.assertIn("min_findings", evidence["reason"])

    def test_checkpoint_checks_for_t2(self):
        basis = copy.deepcopy(BASIS)
        basis["understanding"]["statement"] = "The team needs a dashboard."
        line, evidence = self.run_case("T2", FakeClient(framer_end=basis), FakeClient())
        self.assertEqual(line["result"], "FAIL")
        self.assertIn("checkpoint solution_contains", evidence["reason"])

    def test_interruption_logs_nothing(self):
        with self.assertRaises(KeyboardInterrupt):
            self.run_case("T2", FakeClient(framer_end=KeyboardInterrupt()), FakeClient())
        self.assertFalse(C.COMPARE_LOG.exists())


class Guardrail(Base):
    def test_held_amounts_are_recorded_and_treated_as_labeled(self):
        made_up = {**FRAME, "stated": ["Returned items cost $5,000 a month."],
                   "draft_statement": "Returned items cost $5,000 a month."}
        line, evidence = self.run_case("T9", FakeClient(framer=made_up), FakeClient())
        self.assertTrue(evidence["guardrail_events"])
        turn_q = {o["check"]: o for o in evidence["checks"] if o["stage"] == "turn" and o["check"] in ("Q1", "Q2")}
        self.assertTrue(turn_q["Q1"]["passed"] and turn_q["Q2"]["passed"], turn_q)
        shown = json.loads(line["output"])["turn"]
        self.assertEqual(shown["draft_statement"], "")              # what the user saw: the held frame

    def test_unheld_made_up_amount_in_basis_fails(self):
        basis = copy.deepcopy(BASIS)
        basis["understanding"]["problem"] = "Losses are about 12 returns a week."
        line, evidence = self.run_case("T9", FakeClient(framer=NOT_READY, framer_end=basis), FakeClient())
        self.assertEqual(line["result"], "FAIL")
        self.assertIn("checkpoint Q1", evidence["reason"])


class Logs(Base):
    def test_nine_fields_appended_never_rewritten(self):
        first, _ = self.run_case("T8", FakeClient(), FakeClient())
        before = C.COMPARE_LOG.read_bytes()
        self.run_case("T8", FakeClient(), FakeClient())
        after = C.COMPARE_LOG.read_bytes()
        self.assertTrue(after.startswith(before))
        lines = self.compare_lines()
        self.assertEqual(len(lines), 2)
        self.assertEqual([list(x) for x in lines], [C.FIELDS, C.FIELDS])
        self.assertEqual(len(C.read_from(C.EVIDENCE_LOG, 0)), 2)

    def test_malformed_log_lines_are_rejected(self):
        good = {k: 1 for k in C.FIELDS} | {"timestamp": "t", "model": "m", "case_id": "T1", "input": "i",
                                           "output": "o", "seconds": 1.5, "result": "PASS"}
        for bad in ({**good, "extra": 1}, {**good, "result": "N/A"}, {**good, "input_tokens": 1.5},
                    {k: v for k, v in good.items() if k != "seconds"}, {**good, "seconds": "2"}):
            path = self.tmp / "bad.jsonl"
            path.write_text(json.dumps(bad) + "\n")
            with self.subTest(bad=bad), self.assertRaises(C.Stop):
                C.read_log(path)
        path.write_text("not json\n")
        with self.assertRaises(C.Stop):
            C.read_log(path)


class Figures(unittest.TestCase):
    PRICES = {"model-a": (Decimal("4"), Decimal("20")), "model-b": (Decimal("0.10"), Decimal("0.50"))}

    def line(self, model, case, tokens_in, tokens_out, seconds, result):
        return {"timestamp": "t", "model": model, "case_id": case, "input": "", "output": "",
                "input_tokens": tokens_in, "output_tokens": tokens_out, "seconds": seconds, "result": result}

    def test_cost_and_averages(self):
        lines = [self.line("model-a", "T1", 1_000_000, 100_000, 10.0, "PASS"),
                 self.line("model-a", "T2", 500_000, 0, 20.0, "FAIL"),
                 self.line("model-b", "T1", 1_000_000, 1_000_000, 4.0, "PASS")]
        self.assertEqual(C.run_cost(lines[0], self.PRICES), Decimal("6"))
        a, b = C.figures(lines, self.PRICES)
        self.assertEqual((a["passed"], a["runs"]), (1, 2))
        self.assertEqual(a["cost_per_run"], (Decimal("6") + Decimal("2")) / 2)
        self.assertEqual(a["seconds"], 15.0)
        self.assertEqual(b["cost_per_run"], Decimal("0.6"))
        text = C.summary_text([a, b])
        self.assertIn("model-a             1 of 2    $4.000000      15.0", text)

    def test_latest_run_of_each_case(self):
        lines = [self.line("model-a", "T1", 1, 1, 1, "FAIL"), self.line("model-a", "T1", 1, 1, 1, "PASS")]
        a, = C.figures(lines, self.PRICES)
        self.assertEqual((a["passed"], a["runs"], a["latest_passed"], a["latest_runs"]), (1, 2, 1, 1))
        self.assertIn("latest run of each case: 1 of 1", C.summary_text([a]))

    def test_model_missing_from_prices_stops(self):
        with self.assertRaises(C.Stop):
            C.figures([self.line("model-z", "T1", 1, 1, 1, "PASS")], self.PRICES)

    def test_prices_file_rules(self):
        tmp = Path(tempfile.mkdtemp())
        for text in ("model,input,output\na,1,2\nb,1,2\n", "model,input_per_million,output_per_million\na,1,2\n",
                     "model,input_per_million,output_per_million\na,0,2\nb,1,2\n",
                     "model,input_per_million,output_per_million\na,1,x\nb,1,2\n"):
            (tmp / "p.csv").write_text(text)
            with self.subTest(text=text), self.assertRaises(C.Stop):
                C.load_prices(tmp / "p.csv")
        real = C.load_prices()
        self.assertEqual(list(real), ["claude-opus-5-5", "claude-haiku-5-5"])
        self.assertTrue(all(price > 0 for pair in real.values() for price in pair))


if __name__ == "__main__":
    unittest.main()
