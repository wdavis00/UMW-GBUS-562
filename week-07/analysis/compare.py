"""Compare any number of candidates (model and effort) over complete sessions.

Descriptive only: counts, means, ranges and sample standard deviations. No significance test, no
sample-size rule and no score. Functional results are reported first.
"""

import statistics
from dataclasses import dataclass, field
from decimal import Decimal

from .functional import Result
from .sessions import Session


def describe(values: list) -> dict | None:
    if not values:
        return None
    numbers = [float(v) for v in values]
    out = {"n": len(numbers), "mean": statistics.fmean(numbers), "min": min(numbers), "max": max(numbers)}
    out["stdev"] = statistics.stdev(numbers) if len(numbers) > 1 else None
    return out


def mean_decimal(values: list[Decimal]) -> Decimal | None:
    return sum(values, Decimal(0)) / len(values) if values else None


@dataclass
class Candidate:
    model: str
    effort: str | None
    sessions: list[Session] = field(default_factory=list)

    @property
    def key(self) -> tuple[str, str]:
        return (self.model, self.effort or "")


def group(sessions: list[Session]) -> list[Candidate]:
    candidates: dict[tuple, Candidate] = {}
    for session in sessions:
        key = (session.model, session.effort or "")
        candidates.setdefault(key, Candidate(session.model, session.effort)).sessions.append(session)
    return [candidates[key] for key in sorted(candidates)]


def summarize(candidate: Candidate, functional: dict[str, Result] | None = None,
              progress: set[str] | None = None) -> dict:
    """Summarize one candidate. progress limits which sessions count (for example {"reviewed"})."""
    sessions = [s for s in candidate.sessions if progress is None or s.progress in progress]
    costs = [s.api_cost for s in sessions]
    priced = [c for c in costs if c is not None]
    call_costs = [c.cost for s in sessions for c in s.calls if c.cost is not None]
    summary = {
        "model": candidate.model,
        "effort": candidate.effort,
        "sessions": len(sessions),
        "progress": {p: sum(1 for s in sessions if s.progress == p)
                     for p in ("reviewed", "basis_built", "framing_only")},
        "functional": None,
        "runtime": {
            "calls_per_session": describe([s.call_count for s in sessions]),
            "turns_per_session": describe([s.turns for s in sessions]),
            "wait_seconds_per_session": describe([s.wait_seconds for s in sessions]),
            "failed_calls": sum(s.failed_calls for s in sessions),
        },
        "economic": {
            "input_tokens_per_session": describe([s.input_tokens for s in sessions]),
            "output_tokens_per_session": describe([s.output_tokens for s in sessions]),
            "sessions_priced": len(priced),
            "sessions_unpriced": len(costs) - len(priced),
            "mean_api_cost_per_session": mean_decimal(priced) if len(priced) == len(costs) else None,
            "api_cost_per_session": describe(priced) if len(priced) == len(costs) else None,
            # Kept separate and labeled: the cost of one call is not the cost of one session.
            "mean_api_cost_per_call": mean_decimal(call_costs),
        },
    }
    if functional is not None:
        judged = [functional[s.session_id] for s in sessions if s.session_id in functional]
        types: dict[str, dict[str, int]] = {}
        for result in judged:
            for failure in result.failures:
                entry = types.setdefault(failure.type, {"count": 0, "material": 0, "human_handling": 0})
                entry["count"] += 1
                entry["material"] += failure.material
                entry["human_handling"] += failure.human_handling
        summary["functional"] = {
            "sessions_judged": len(judged),
            "sessions_not_judged": len(sessions) - len(judged),
            "acceptable": sum(1 for r in judged if r.acceptable is True),
            "not_acceptable": sum(1 for r in judged if r.acceptable is False),
            "pending": sum(1 for r in judged if r.acceptable is None),
            "sessions_with_material_failure": sum(1 for r in judged if r.material_failures),
            "failures_by_type": dict(sorted(types.items())),
        }
    return summary


def compare(sessions: list[Session], functional: dict[str, Result] | None = None,
            progress: set[str] | None = None) -> list[dict]:
    return [summarize(c, functional, progress) for c in group(sessions)]
