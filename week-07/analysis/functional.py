"""Functional results recorded by an evaluator, kept beside the telemetry and never derived from it.

There is no scoring formula. Cost and speed are reported next to these results; they never
outweigh them automatically.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from .evidence import EvidenceError

SCHEMA = "week07-functional/1"
ACCEPTABLE = (True, False, None)   # None: not yet judged


@dataclass(frozen=True)
class Failure:
    type: str
    material: bool
    human_handling: bool
    evidence: str


@dataclass(frozen=True)
class Result:
    session_id: str
    acceptable: bool | None
    failures: tuple[Failure, ...]
    notes: str

    @property
    def material_failures(self) -> int:
        return sum(1 for f in self.failures if f.material)


def load_functional(path) -> dict[str, Result]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise EvidenceError(f"functional results must declare schema {SCHEMA}")
    if not isinstance(data.get("results"), list):
        raise EvidenceError("results must be a list")
    results = {}
    for index, item in enumerate(data["results"]):
        where = f"results[{index}]"
        if not isinstance(item, dict) or not isinstance(item.get("session_id"), str) or not item["session_id"]:
            raise EvidenceError(f"{where}: session_id is required")
        if item["session_id"] in results:
            raise EvidenceError(f"{where}: {item['session_id']} is listed twice")
        if item.get("acceptable") not in ACCEPTABLE or "acceptable" not in item:
            raise EvidenceError(f"{where}: acceptable must be true, false or null")
        failures = []
        for f_index, failure in enumerate(item.get("failures", [])):
            f_where = f"{where}.failures[{f_index}]"
            if not isinstance(failure, dict) or not isinstance(failure.get("type"), str) or not failure["type"]:
                raise EvidenceError(f"{f_where}: type is required")
            for flag in ("material", "human_handling"):
                if not isinstance(failure.get(flag), bool):
                    raise EvidenceError(f"{f_where}: {flag} must be true or false")
            if not isinstance(failure.get("evidence"), str) or not failure["evidence"].strip():
                raise EvidenceError(f"{f_where}: evidence reference is required")
            failures.append(Failure(failure["type"], failure["material"], failure["human_handling"],
                                    failure["evidence"]))
        if item["acceptable"] is True and any(f.material for f in failures):
            raise EvidenceError(f"{where}: an acceptable session cannot have a material failure")
        results[item["session_id"]] = Result(item["session_id"], item["acceptable"], tuple(failures),
                                             item.get("notes", ""))
    return results
