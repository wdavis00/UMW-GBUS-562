"""Per-call costs and complete-session aggregation.

A complete framing session makes several model calls (one per conversational turn, one for each
terminal basis, one for the Independent Review), so its API cost is the sum of all its call costs.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from .evidence import Call, Event, EvidenceError
from .pricing import PriceTable


class MixedSessionError(EvidenceError):
    """One session's calls name more than one model or effort. The product uses one of each."""


@dataclass(frozen=True)
class CallCost:
    call: Call
    cost: Decimal | None        # None: no verified price, or no usage reported
    note: str | None


def cost_call(call: Call, prices: PriceTable | None) -> CallCost:
    if not call.usage_reported:
        return CallCost(call, None, "no usage reported")
    price = prices.lookup(call.model) if prices else None
    if price is None:
        return CallCost(call, None, "no verified price")
    return CallCost(call, price.call_cost(call.input_tokens, call.output_tokens), None)


@dataclass
class Session:
    session_id: str
    model: str
    effort: str | None
    calls: list[CallCost]
    outcome: str | None = None              # terminal choice saved by the product, if any
    events: dict[str, int] = field(default_factory=dict)

    @property
    def call_count(self) -> int:
        return len(self.calls)

    def _count(self, kind: str, succeeded: bool = True) -> int:
        return sum(1 for c in self.calls if c.call.kind == kind and c.call.succeeded == succeeded)

    @property
    def turns(self) -> int:
        """Completed conversational turns: successful Framer turn calls."""
        return self._count("turn")

    @property
    def basis_calls(self) -> int:
        return self._count("basis")

    @property
    def review_calls(self) -> int:
        return self._count("review")

    @property
    def failed_calls(self) -> int:
        return sum(1 for c in self.calls if not c.call.succeeded)

    @property
    def input_tokens(self) -> int:
        return sum(c.call.input_tokens or 0 for c in self.calls)

    @property
    def output_tokens(self) -> int:
        return sum(c.call.output_tokens or 0 for c in self.calls)

    @property
    def wait_seconds(self) -> float:
        return round(sum(c.call.elapsed_seconds or 0.0 for c in self.calls), 2)

    @property
    def usage_complete(self) -> bool:
        return all(c.call.usage_reported for c in self.calls)

    @property
    def api_cost(self) -> Decimal | None:
        """Sum of every call's cost; None if any call cannot be priced."""
        if any(c.cost is None and c.call.usage_reported for c in self.calls):
            return None
        return sum((c.cost for c in self.calls if c.cost is not None), Decimal(0))

    @property
    def progress(self) -> str:
        """How far the session got, read from its calls (telemetry, not a quality judgment)."""
        if self.review_calls:
            return "reviewed"
        if self.basis_calls:
            return "basis_built"
        return "framing_only"

    @property
    def sources(self) -> list[str]:
        return sorted({c.call.source for c in self.calls if c.call.source})


@dataclass
class Aggregation:
    sessions: list[Session]
    unsessioned_calls: list[CallCost]


def aggregate(calls: list[Call], events: list[Event] = (), prices: PriceTable | None = None,
              outcomes: dict[str, str] | None = None, sources: set[str] | None = None) -> Aggregation:
    """Group calls by session id. Calls with no session id cannot belong to a session."""
    grouped: dict[str, list[CallCost]] = {}
    loose = []
    for call in calls:
        if sources is not None and call.source not in sources:
            continue
        priced = cost_call(call, prices)
        if call.session_id is None:
            loose.append(priced)
        else:
            grouped.setdefault(call.session_id, []).append(priced)
    sessions = []
    for session_id, items in grouped.items():
        models = {c.call.model for c in items}
        efforts = {c.call.effort for c in items}
        if len(models) > 1 or len(efforts) > 1:
            raise MixedSessionError(f"session {session_id} mixes models {sorted(models)} "
                                    f"or efforts {sorted(map(str, efforts))}")
        counts: dict[str, int] = {}
        for event in events:
            if event.session_id == session_id:
                counts[event.event] = counts.get(event.event, 0) + 1
        sessions.append(Session(session_id, models.pop(), efforts.pop(), items,
                                (outcomes or {}).get(session_id), counts))
    sessions.sort(key=lambda s: (s.calls[0].call.timestamp, s.session_id))
    return Aggregation(sessions, loose)
