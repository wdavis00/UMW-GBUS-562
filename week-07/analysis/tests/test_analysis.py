"""Deterministic tests on synthetic fixtures. No model call, no network, no real prices."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

from analysis import business, compare, evidence, functional, pricing, report, sessions

FIX = Path(__file__).parent / "fixtures"
CALLS, PRICES, FUNCTIONAL = FIX / "calls.synthetic.jsonl", FIX / "prices.synthetic.json", FIX / "functional.synthetic.json"
TEMPLATES = Path(__file__).resolve().parents[2] / "templates"


def write(tmp: Path, name: str, text: str) -> Path:
    path = tmp / name
    path.write_text(text, encoding="utf-8")
    return path


def base_call(**changes) -> dict:
    record = {"timestamp": "2026-01-01T00:00:00+00:00", "event": "model_call", "run_id": "r", "session_id": "s",
              "source": "x", "case_id": None, "role": "framer", "model": "model-a", "effort": "medium",
              "input_tokens": 10, "output_tokens": 1, "elapsed_seconds": 1.0, "stop_reason": "end_turn", "error": None}
    record.update(changes)
    return record


class Loaded(unittest.TestCase):
    def setUp(self):
        self.calls, self.events = evidence.load_run_log(CALLS)
        self.prices = pricing.load_prices(PRICES)
        self.agg = sessions.aggregate(self.calls, self.events, self.prices)
        self.by_id = {s.session_id: s for s in self.agg.sessions}


class Evidence(Loaded):
    def test_loads_calls_and_events(self):
        self.assertEqual(len(self.calls), 12)
        self.assertEqual([e.event for e in self.events], ["guardrail_hold"])
        self.assertEqual(self.calls[0].request_id, "r01")

    def test_role_kinds(self):
        kinds = {c.role: c.kind for c in self.calls}
        self.assertEqual(kinds, {"framer": "turn", "framer_end": "basis", "reviewer": "review"})
        self.assertEqual(evidence.parse_record(base_call(role="fidelity_H", run_id="x", request_id="x"), 1).kind, "other")

    def test_malformed_rejected(self):
        bad = [
            "not json",
            json.dumps([1, 2]),
            json.dumps({"no": "event"}),
            json.dumps({k: v for k, v in base_call().items() if k != "model"}),
            json.dumps(base_call(input_tokens=-1)),
            json.dumps(base_call(output_tokens=1.5)),
            json.dumps(base_call(input_tokens=True)),
            json.dumps(base_call(input_tokens=None)),          # missing usage on a successful call
            json.dumps(base_call(elapsed_seconds="2")),
            json.dumps(base_call(model="")),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for index, line in enumerate(bad):
                path = write(Path(tmp), f"bad{index}.jsonl", json.dumps(base_call()) + "\n" + line + "\n")
                with self.subTest(line=line), self.assertRaises(evidence.EvidenceError):
                    evidence.load_run_log(path)

    def test_failed_call_may_lack_usage(self):
        call = evidence.parse_record({**base_call(input_tokens=None, output_tokens=None, error="api_error"),
                                      "request_id": "r"}, 1)
        self.assertFalse(call.usage_reported)
        self.assertFalse(call.succeeded)

    def test_session_outcomes(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "session-20260101T000000-sa1"
            folder.mkdir()
            write(folder, "basis.json", json.dumps({"status": "confirm"}))
            self.assertEqual(evidence.load_session_outcomes(tmp), {"sa1": "confirm"})
            write(folder, "basis.json", json.dumps({"basis": {}}))
            with self.assertRaises(evidence.EvidenceError):
                evidence.load_session_outcomes(tmp)


class Pricing(unittest.TestCase):
    def test_lookup_and_call_cost(self):
        table = pricing.load_prices(PRICES)
        self.assertTrue(table.synthetic)
        self.assertEqual(table.models, ["model-a", "model-b"])
        price = table.lookup("model-a")
        # 1,000,000 input at 1.00 + 100,000 output at 10.00 per million = 2.00
        self.assertEqual(price.call_cost(1_000_000, 100_000), Decimal("2.00"))
        self.assertEqual(price.call_cost(1000, 200), Decimal("0.003"))
        self.assertIsNone(table.lookup("model-c"))

    def test_per_thousand_unit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write(Path(tmp), "p.json", json.dumps({"schema": pricing.SCHEMA, "currency": "USD",
                         "unit": "per_thousand_tokens", "prices": [{"model": "m", "input": "1", "output": "2",
                         "source": "s", "checked": "d"}]}))
            self.assertEqual(pricing.load_prices(path).lookup("m").call_cost(1000, 1000), Decimal("3"))

    def test_template_is_empty_and_valid(self):
        table = pricing.load_prices(TEMPLATES / "prices.template.json")
        self.assertEqual(table.models, [])
        self.assertFalse(table.synthetic)

    def test_bad_price_files(self):
        good = {"model": "m", "input": "1", "output": "2", "source": "s", "checked": "d"}
        cases = [
            {"schema": "other", "currency": "USD", "unit": "per_million_tokens", "prices": []},
            {"schema": pricing.SCHEMA, "currency": "USD", "unit": "per_token", "prices": []},
            {"schema": pricing.SCHEMA, "currency": "USD", "unit": "per_million_tokens", "prices": [good, good]},
            {"schema": pricing.SCHEMA, "currency": "USD", "unit": "per_million_tokens", "prices": [{**good, "source": ""}]},
            {"schema": pricing.SCHEMA, "currency": "USD", "unit": "per_million_tokens", "prices": [{**good, "checked": None}]},
            {"schema": pricing.SCHEMA, "currency": "USD", "unit": "per_million_tokens", "prices": [{**good, "input": "-1"}]},
            {"schema": pricing.SCHEMA, "currency": "USD", "unit": "per_million_tokens", "prices": [{**good, "output": "abc"}]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(cases):
                path = write(Path(tmp), f"p{index}.json", json.dumps(case))
                with self.subTest(index=index), self.assertRaises(pricing.PriceError):
                    pricing.load_prices(path)


class Sessions(Loaded):
    def test_grouping_and_unsessioned(self):
        self.assertEqual([s.session_id for s in self.agg.sessions], ["sa1", "sa2", "sb1", "sc1"])
        self.assertEqual(len(self.agg.unsessioned_calls), 1)

    def test_complete_session_totals(self):
        s = self.by_id["sa1"]
        self.assertEqual((s.call_count, s.turns, s.basis_calls, s.review_calls), (4, 2, 1, 1))
        self.assertEqual((s.input_tokens, s.output_tokens, s.wait_seconds), (10000, 3500, 35.0))
        # session cost = sum of call costs (model-a: 1.00 in, 10.00 out per million)
        expected = sum(Decimal(i) * 1 / 10**6 + Decimal(o) * 10 / 10**6
                       for i, o in [(1000, 200), (2000, 300), (4000, 1000), (3000, 2000)])
        self.assertEqual(s.api_cost, expected)
        self.assertEqual(s.api_cost, Decimal("0.045"))
        self.assertEqual(s.progress, "reviewed")

    def test_failed_call_counted_not_billed(self):
        s = self.by_id["sb1"]
        self.assertEqual((s.call_count, s.turns, s.failed_calls), (4, 1, 1))
        self.assertFalse(s.usage_complete)
        # (1500*2 + 150*8) + (3500*2 + 700*8) + (2500*2 + 1500*8) = 33,800 per million
        self.assertEqual(s.api_cost, Decimal("0.0338"))
        self.assertEqual(s.wait_seconds, 21.5)

    def test_incomplete_session_and_events(self):
        s = self.by_id["sa2"]
        self.assertEqual(s.progress, "basis_built")
        self.assertEqual(s.events, {"guardrail_hold": 1})
        self.assertEqual(self.by_id["sc1"].progress, "framing_only")

    def test_missing_price_is_not_zero(self):
        s = self.by_id["sc1"]
        self.assertIsNone(s.api_cost)
        self.assertEqual(s.calls[0].note, "no verified price")
        unpriced = sessions.aggregate(self.calls, self.events, None)
        self.assertTrue(all(x.api_cost is None for x in unpriced.sessions))

    def test_mixed_models_rejected(self):
        mixed = [evidence.parse_record({**base_call(model=m, run_id=m), "request_id": m}, n)
                 for n, m in enumerate(["model-a", "model-b"], 1)]
        with self.assertRaises(sessions.MixedSessionError):
            sessions.aggregate(mixed)
        mixed = [evidence.parse_record({**base_call(effort=e, run_id=e), "request_id": e}, n)
                 for n, e in enumerate(["low", "high"], 1)]
        with self.assertRaises(sessions.MixedSessionError):
            sessions.aggregate(mixed)

    def test_source_filter(self):
        agg = sessions.aggregate(self.calls, self.events, self.prices, sources={"nothing"})
        self.assertEqual(agg.sessions, [])

    def test_outcomes_attached(self):
        agg = sessions.aggregate(self.calls, self.events, self.prices, outcomes={"sa1": "confirm"})
        self.assertEqual({s.session_id: s.outcome for s in agg.sessions}["sa1"], "confirm")


class Comparison(Loaded):
    def test_any_number_of_candidates(self):
        results = compare.compare(self.agg.sessions)
        self.assertEqual([(r["model"], r["sessions"]) for r in results],
                         [("model-a", 2), ("model-b", 1), ("model-c", 1)])
        extra = [evidence.parse_record({**base_call(session_id=f"s{n}", model=f"m{n}", run_id=str(n)),
                                        "request_id": str(n)}, n) for n in range(7)]
        self.assertEqual(len(compare.compare(sessions.aggregate(extra).sessions)), 7)
        self.assertEqual(compare.compare([]), [])

    def test_session_mean_vs_call_mean(self):
        a = compare.compare(self.agg.sessions)[0]
        sa2 = Decimal(1000) / 10**6 + Decimal(100) * 10 / 10**6 + Decimal(3000) / 10**6 + Decimal(500) * 10 / 10**6
        self.assertEqual(a["economic"]["mean_api_cost_per_session"], (Decimal("0.045") + sa2) / 2)
        self.assertEqual(a["economic"]["mean_api_cost_per_call"], (Decimal("0.045") + sa2) / 6)
        self.assertEqual(a["runtime"]["calls_per_session"]["mean"], 3.0)
        self.assertEqual(a["runtime"]["turns_per_session"], {"n": 2, "mean": 1.5, "min": 1.0, "max": 2.0,
                                                             "stdev": 0.7071067811865476})

    def test_unpriced_candidate(self):
        c = compare.compare(self.agg.sessions)[2]
        self.assertEqual(c["economic"]["sessions_unpriced"], 1)
        self.assertIsNone(c["economic"]["mean_api_cost_per_session"])
        self.assertIsNone(c["runtime"]["turns_per_session"]["stdev"])

    def test_progress_filter(self):
        a = compare.compare(self.agg.sessions, progress={"reviewed"})[0]
        self.assertEqual(a["sessions"], 1)
        self.assertEqual(a["economic"]["mean_api_cost_per_session"], Decimal("0.045"))

    def test_functional_reported(self):
        results = functional.load_functional(FUNCTIONAL)
        a, b, c = compare.compare(self.agg.sessions, results)
        self.assertEqual(a["functional"]["acceptable"], 1)
        self.assertEqual(a["functional"]["not_acceptable"], 1)
        self.assertEqual(a["functional"]["sessions_with_material_failure"], 1)
        self.assertEqual(a["functional"]["failures_by_type"]["solution_in_problem"],
                         {"count": 1, "material": 1, "human_handling": 1})
        self.assertEqual(b["functional"]["pending"], 1)
        self.assertEqual(c["functional"]["sessions_not_judged"], 1)

    def test_repeatable(self):
        first = json.dumps(compare.compare(self.agg.sessions, functional.load_functional(FUNCTIONAL)),
                           default=str, sort_keys=True)
        calls, events = evidence.load_run_log(CALLS)
        again = sessions.aggregate(calls, events, pricing.load_prices(PRICES))
        second = json.dumps(compare.compare(again.sessions, functional.load_functional(FUNCTIONAL)),
                            default=str, sort_keys=True)
        self.assertEqual(first, second)


class Functional(unittest.TestCase):
    def test_template_valid_and_empty(self):
        self.assertEqual(functional.load_functional(TEMPLATES / "functional-results.template.json"), {})

    def test_bad_results(self):
        ok_failure = {"type": "t", "material": True, "human_handling": False, "evidence": "e"}
        cases = [
            {"schema": "x", "results": []},
            {"schema": functional.SCHEMA, "results": [{"session_id": "s"}]},
            {"schema": functional.SCHEMA, "results": [{"session_id": "s", "acceptable": "yes"}]},
            {"schema": functional.SCHEMA, "results": [{"session_id": "s", "acceptable": None}] * 2},
            {"schema": functional.SCHEMA, "results": [{"session_id": "s", "acceptable": False,
                                                        "failures": [{**ok_failure, "evidence": ""}]}]},
            {"schema": functional.SCHEMA, "results": [{"session_id": "s", "acceptable": False,
                                                        "failures": [{**ok_failure, "material": "yes"}]}]},
            {"schema": functional.SCHEMA, "results": [{"session_id": "s", "acceptable": True,
                                                        "failures": [ok_failure]}]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(cases):
                path = write(Path(tmp), f"f{index}.json", json.dumps(case))
                with self.subTest(index=index), self.assertRaises(evidence.EvidenceError):
                    functional.load_functional(path)


class Business(unittest.TestCase):
    def test_failure_cost(self):
        f = business.failure_cost("t", 2, 10, consequence_cost="5", consequence_source="fixture",
                                  handling_hours="0.5", handling_source="fixture",
                                  labor_rate="40", labor_rate_source="fixture")
        self.assertEqual(f.rate, Decimal("0.2"))
        self.assertEqual(f.cost_per_occurrence, Decimal("25.0"))
        self.assertEqual(f.expected_cost_per_session, Decimal("5.00"))
        g = business.failure_cost("u", 1, 4)          # observed, but no cost assumptions yet
        self.assertEqual(g.expected_cost_per_session, Decimal(0))
        self.assertEqual(business.expected_failure_cost([f, g]), Decimal("5.00"))

    def test_sources_required(self):
        with self.assertRaises(business.AssumptionError):
            business.failure_cost("t", 1, 2, consequence_cost="5")
        with self.assertRaises(business.AssumptionError):
            business.failure_cost("t", 1, 2, handling_hours="1", handling_source="x")   # rate missing
        with self.assertRaises(business.AssumptionError):
            business.failure_cost("t", 3, 2)
        with self.assertRaises(business.AssumptionError):
            business.failure_cost("t", 0, 0)
        with self.assertRaises(business.AssumptionError):
            business.human_alternative("analyst", "50", "", "2", "fixture")
        with self.assertRaises(business.AssumptionError):
            business.period_total("1", "100", "")

    def test_human_alternative(self):
        h = business.human_alternative("fixture role", "50", "fixture", "1.5", "fixture")
        self.assertEqual(h.cost, Decimal("75.0"))

    def test_cost_per_successful_outcome(self):
        self.assertEqual(business.cost_per_successful_outcome("0.04", "0.8"), Decimal("0.05"))
        self.assertEqual(business.cost_per_successful_outcome("0.04", "0.5", expected_failure_cost_per_session="1",
                                                              human_handling_per_session="0.96"), Decimal("4"))
        for rate in ("0", "1.5"):
            with self.assertRaises(business.AssumptionError):
                business.cost_per_successful_outcome("0.04", rate)
        self.assertEqual(business.period_total("0.05", 200, "fixture"), Decimal("10.00"))


class Report(unittest.TestCase):
    def test_report_runs_and_labels_synthetic(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.json"
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                report.main(["--calls", str(CALLS), "--prices", str(PRICES), "--functional", str(FUNCTIONAL),
                             "--json", str(out)])
            text = buffer.getvalue()
            self.assertIn("synthetic fixture prices", text)
            self.assertIn("| sa1 | model-a | medium | 4 | 2 | 1 | 1 | 10000 | 3500 | 35.0 | 0.045000 |", text)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["sessions"][0]["api_cost"], "0.045")
            self.assertEqual(len(data["candidates"]), 3)


if __name__ == "__main__":
    unittest.main()
