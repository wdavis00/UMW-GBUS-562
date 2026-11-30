"""Print per-call, per-session and per-candidate tables from saved evidence.

    python -m analysis.report --calls RUN_LOG [--prices FILE] [--functional FILE]
                              [--sessions-dir DIR] [--source NAME ...] [--json OUT]

Run from week-07/. Reads only; writes nothing unless --json is given. Makes no model call.
"""

import argparse
import json
from decimal import Decimal

from .compare import compare
from .evidence import load_run_log, load_session_outcomes
from .functional import load_functional
from .pricing import load_prices
from .sessions import aggregate


def money(value) -> str:
    return "n/a" if value is None else f"{value:.6f}"


def to_json(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(type(value).__name__)


def build(args) -> dict:
    calls, events = load_run_log(args.calls)
    prices = load_prices(args.prices) if args.prices else None
    outcomes = load_session_outcomes(args.sessions_dir) if args.sessions_dir else None
    functional = load_functional(args.functional) if args.functional else None
    result = aggregate(calls, events, prices, outcomes, set(args.source) if args.source else None)
    return {
        "prices_synthetic": bool(prices and prices.synthetic),
        "calls": [{"session_id": c.call.session_id, "request_id": c.call.request_id, "role": c.call.role,
                   "kind": c.call.kind, "model": c.call.model, "effort": c.call.effort,
                   "input_tokens": c.call.input_tokens, "output_tokens": c.call.output_tokens,
                   "elapsed_seconds": c.call.elapsed_seconds, "error": c.call.error,
                   "cost": c.cost, "cost_note": c.note}
                  for s in result.sessions for c in s.calls],
        "sessions": [{"session_id": s.session_id, "model": s.model, "effort": s.effort,
                      "calls": s.call_count, "turns": s.turns, "basis_calls": s.basis_calls,
                      "review_calls": s.review_calls, "failed_calls": s.failed_calls,
                      "input_tokens": s.input_tokens, "output_tokens": s.output_tokens,
                      "wait_seconds": s.wait_seconds, "api_cost": s.api_cost,
                      "usage_complete": s.usage_complete, "progress": s.progress,
                      "outcome": s.outcome, "events": s.events, "sources": s.sources}
                     for s in result.sessions],
        "unsessioned_calls": len(result.unsessioned_calls),
        "candidates": compare(result.sessions, functional),
    }


def render(data: dict) -> str:
    lines = []
    if data["prices_synthetic"]:
        lines.append("NOTE: synthetic fixture prices. These are not real model prices.\n")
    lines.append("| session | model | effort | calls | turns | basis | review | in tok | out tok | wait s | API cost | progress | outcome |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s in data["sessions"]:
        lines.append(f"| {s['session_id']} | {s['model']} | {s['effort']} | {s['calls']} | {s['turns']} | "
                     f"{s['basis_calls']} | {s['review_calls']} | {s['input_tokens']} | {s['output_tokens']} | "
                     f"{s['wait_seconds']} | {money(s['api_cost'])} | {s['progress']} | {s['outcome'] or ''} |")
    lines.append(f"\nCalls with no session id (not aggregated): {data['unsessioned_calls']}\n")
    for c in data["candidates"]:
        lines.append(f"## {c['model']} ({c['effort']}): {c['sessions']} sessions")
        if c["functional"]:
            lines.append(f"- functional: {json.dumps(c['functional'])}")
        lines.append(f"- runtime: {json.dumps(c['runtime'])}")
        lines.append(f"- economic: {json.dumps(c['economic'], default=to_json)}")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--calls", required=True, help="run-level log (JSON lines)")
    parser.add_argument("--prices", help="verified price file (see templates/prices.template.json)")
    parser.add_argument("--functional", help="functional results file")
    parser.add_argument("--sessions-dir", help="the product's saved session folders, for terminal outcomes")
    parser.add_argument("--source", action="append", help="only calls with this source (repeatable)")
    parser.add_argument("--json", help="also write the full result as JSON to this path")
    args = parser.parse_args(argv)
    data = build(args)
    print(render(data))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as out:
            json.dump(data, out, indent=2, default=to_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
