"""Load per-call evidence into one normalized shape, rejecting malformed input.

Terms used throughout this package:
- model/API call: one request sent to a model and its one returned response;
- conversational turn: one user message followed by the Framer's response;
- complete framing session: the whole user-facing job, from the opening message through the
  terminal basis and, when completed, the Independent Review and saved outputs;
- evaluation cycle: a collection of sessions or tests used to evaluate one or more models.

The source format read here is the capstone's run-level diagnostic log (one JSON object per line,
written by problem_framer.write_log). Its "run_id" names one handled request, so it is kept as
"request_id" and the word "run" is not used for anything else.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

# How the current product's call roles map to the job they do. Other roles in older diagnostic
# records (review_A, fidelity_H, ...) are kept as "other" and never counted as turns.
ROLE_KINDS = {"framer": "turn", "framer_end": "basis", "reviewer": "review"}

CALL_FIELDS = ("request_id", "session_id", "source", "case_id", "role", "model", "effort",
               "input_tokens", "output_tokens", "elapsed_seconds", "stop_reason", "error")


class EvidenceError(ValueError):
    """The evidence is malformed. Nothing is repaired or guessed."""


@dataclass(frozen=True)
class Call:
    """One model/API call."""
    line: int
    timestamp: str
    request_id: str
    session_id: str | None
    source: str | None
    case_id: str | None
    role: str
    model: str
    effort: str | None
    input_tokens: int | None
    output_tokens: int | None
    elapsed_seconds: float | None
    stop_reason: str | None
    error: str | None

    @property
    def kind(self) -> str:
        return ROLE_KINDS.get(self.role, "other")

    @property
    def succeeded(self) -> bool:
        return self.error is None

    @property
    def usage_reported(self) -> bool:
        return self.input_tokens is not None and self.output_tokens is not None


@dataclass(frozen=True)
class Event:
    """A non-call record kept for context (for example a guardrail hold)."""
    line: int
    event: str
    session_id: str | None
    record: dict = field(compare=False)


def _count(value, name: str, line: int, optional: bool) -> int | None:
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise EvidenceError(f"line {line}: {name} must be a non-negative integer")
    return value


def _seconds(value, line: int) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise EvidenceError(f"line {line}: elapsed_seconds must be a non-negative number")
    return float(value)


def _text(record: dict, name: str, line: int, optional: bool = True) -> str | None:
    value = record.get(name)
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip():
        raise EvidenceError(f"line {line}: {name} must be a non-empty string")
    return value


def parse_record(record, line: int) -> Call | Event:
    if not isinstance(record, dict):
        raise EvidenceError(f"line {line}: not a JSON object")
    event = record.get("event")
    if not isinstance(event, str) or not event:
        raise EvidenceError(f"line {line}: missing event")
    if event != "model_call":
        return Event(line, event, record.get("session_id"), record)
    missing = [name for name in CALL_FIELDS if name not in record]
    if missing:
        raise EvidenceError(f"line {line}: model_call is missing {', '.join(missing)}")
    error = _text(record, "error", line)
    # A failed call may have no usage (the API returned no response); a successful one must.
    usage_optional = error is not None
    return Call(
        line=line,
        timestamp=_text(record, "timestamp", line, optional=False),
        request_id=_text(record, "request_id", line, optional=False),
        session_id=_text(record, "session_id", line),
        source=_text(record, "source", line),
        case_id=_text(record, "case_id", line),
        role=_text(record, "role", line, optional=False),
        model=_text(record, "model", line, optional=False),
        effort=_text(record, "effort", line),
        input_tokens=_count(record["input_tokens"], "input_tokens", line, usage_optional),
        output_tokens=_count(record["output_tokens"], "output_tokens", line, usage_optional),
        elapsed_seconds=_seconds(record["elapsed_seconds"], line),
        stop_reason=_text(record, "stop_reason", line),
        error=error,
    )


def load_run_log(path) -> tuple[list[Call], list[Event]]:
    """Read a run-level log. Any malformed line rejects the whole file."""
    calls, events = [], []
    text = Path(path).read_text(encoding="utf-8")
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            record = json.loads(raw)
        except json.JSONDecodeError:
            raise EvidenceError(f"line {number}: not valid JSON") from None
        if isinstance(record, dict) and "run_id" in record and "request_id" not in record:
            record = {**record, "request_id": record["run_id"]}
        item = parse_record(record, number)
        (calls if isinstance(item, Call) else events).append(item)
    return calls, events


def load_session_outcomes(sessions_dir) -> dict[str, str]:
    """Map session id to the terminal choice saved in each session folder's basis.json.

    The folder name ends with the session id. Only completed sessions have a folder.
    """
    outcomes = {}
    for basis in sorted(Path(sessions_dir).glob("session-*/basis.json")):
        session_id = basis.parent.name.rsplit("-", 1)[-1]
        status = json.loads(basis.read_text(encoding="utf-8")).get("status")
        if not isinstance(status, str):
            raise EvidenceError(f"{basis}: no terminal status")
        outcomes[session_id] = status
    return outcomes
