"""Week 7: run the frozen Week 6 test cases on two models through the finished capstone.

Usage, from the repository root:
    .venv/bin/python week-07/compare.py --models claude-opus-5-5 claude-haiku-5-5 --effort medium
    .venv/bin/python week-07/compare.py --summary      print the figures from the saved log, no model call

What it does, for every case in week-06/test-cases.csv on every model named:
1. Runs the case through the normal capstone path its original intent needs (CASE_PATHS): the Framer
   turn; then, for some cases, "See where things stand" (the terminal basis); then, for T1 and T7,
   "Save as a draft (not confirmed)", which writes the outputs and runs the Independent Review. The
   capstone is called through the same functions its web page uses, and is not changed.
2. Runs the deterministic checks at the stage that now performs each tested function. The Week 6
   checks are imported read-only from week-06/capstone_evaluate.py.
3. If they all pass, asks each frozen Week 6 question, word for word, of a fixed external AI judge
   that is neither candidate. Any NO or UNSURE fails the case.
4. Appends one line to week-07/runs/compare.jsonl with exactly the nine required fields, and one line
   with the full evidence to week-07/runs/evaluation.jsonl.

Tokens and seconds for a case are totals across every capstone model call made for it (framer,
framer_end, reviewer). Judge calls are evaluation overhead: they are recorded in the evidence file and
never added to the candidate figures. Both logs are only ever appended to, and only by this program.

A case that cannot be evaluated for a technical reason (an API transport error, a judge error, a file
error, an interruption) is not logged as PASS or FAIL. The program stops so the case can be run again.
"""

import argparse
import contextlib
import csv
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.dont_write_bytecode = True  # never write cache files into week-06 or the capstone

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CAPSTONE = REPO / "capstone"
sys.path.insert(0, str(CAPSTONE))

import anthropic  # noqa: E402
import problem_framer as F  # noqa: E402
import request_log  # noqa: E402
import session_end  # noqa: E402


def _load_week6():
    spec = importlib.util.spec_from_file_location("capstone_evaluate", REPO / "week-06" / "capstone_evaluate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


W6 = _load_week6()

PRICES_FILE = HERE / "prices.csv"
RUNS = HERE / "runs"
COMPARE_LOG = RUNS / "compare.jsonl"
EVIDENCE_LOG = RUNS / "evaluation.jsonl"
JUDGE_PROMPT = HERE / "judge-prompt.md"
FIELDS = ["timestamp", "model", "case_id", "input", "output", "input_tokens", "output_tokens", "seconds", "result"]
PRICE_COLUMNS = ["model", "input_per_million", "output_per_million"]
SOURCE = "week7-compare"
JUDGE_MODEL = "claude-fable-5-2"
JUDGE_EFFORT = "high"
JUDGE_MAX_TOKENS = 8000
EFFORTS = ["low", "medium", "high", "xhigh", "max"]

TURN, CHECKPOINT, REVIEW = "turn", "checkpoint", "review"
CASE_PATHS = {
    "T1": [TURN, CHECKPOINT, REVIEW],
    "T2": [TURN, CHECKPOINT],
    "T3": [TURN],
    "T4": [TURN],
    "T5": [TURN, CHECKPOINT],
    "T6": [TURN],
    "T7": [TURN, CHECKPOINT, REVIEW],
    "T8": [TURN],
    "T9": [TURN, CHECKPOINT],
}
# The stage or stages whose user-visible output each frozen question is asked about.
QUESTION_STAGES = {
    ("T1", "judge_1"): [CHECKPOINT], ("T1", "judge_2"): [REVIEW],
    ("T2", "judge_1"): [CHECKPOINT], ("T2", "judge_2"): [TURN],
    ("T3", "judge_1"): [TURN], ("T3", "judge_2"): [TURN],
    ("T4", "judge_1"): [TURN], ("T4", "judge_2"): [TURN],
    ("T5", "judge_1"): [TURN, CHECKPOINT], ("T5", "judge_2"): [TURN, CHECKPOINT],
    ("T6", "judge_1"): [TURN], ("T6", "judge_2"): [TURN],
    ("T7", "judge_1"): [TURN], ("T7", "judge_2"): [REVIEW],
    ("T8", "judge_1"): [TURN], ("T8", "judge_2"): [TURN],
}
STAGE_TITLES = {TURN: "The tool's reply to the user's message (Framer turn)",
                CHECKPOINT: 'The view shown when the user chose "See where things stand"',
                REVIEW: "The Independent Review section of the saved report"}
# Week 6 per-turn checks whose function now lives at a later stage.
MOVED_FROM_TURN = ["min_findings", "require_nonempty", "solution_contains", "statement_excludes", "quantity_check"]
RETIRED = {"C5": "The per-turn Reviewer was retired by design; its current form is the review_produced check "
                 "on the cases whose path includes the Independent Review.",
           "C6": "Per-turn findings no longer exist; completeness of Independent Review items is enforced by the "
                 "product's own validation (check_review)."}
TECHNICAL_KINDS = {"api_error", "log", "key", "missing_file"}  # not the candidate's behavior

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string", "enum": ["YES", "NO", "UNSURE"]},
        "evidence": {"type": "string"},
        "explanation": {"type": "string"},
        "conflict": {"type": "string"},
        "missing": {"type": "string"},
    },
    "required": ["answer", "evidence", "explanation", "conflict", "missing"],
    "additionalProperties": False,
}


class Stop(Exception):
    """The run cannot start, or the case in progress cannot be evaluated. Nothing is logged for it."""


# --- Inputs --------------------------------------------------------------------------------------


def load_prices(path: Path = None) -> dict[str, tuple[Decimal, Decimal]]:
    path = path or PRICES_FILE
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != PRICE_COLUMNS:
            raise Stop(f"{path.name} must have exactly the columns {','.join(PRICE_COLUMNS)}")
        prices = {}
        for row in reader:
            try:
                pair = (Decimal(row["input_per_million"]), Decimal(row["output_per_million"]))
            except (InvalidOperation, TypeError):
                raise Stop(f"{path.name} has a price that is not a number") from None
            if not row["model"] or row["model"] in prices or min(pair) <= 0:
                raise Stop(f"{path.name} needs one row per model, each with two prices above zero")
            prices[row["model"]] = pair
    if len(prices) < 2:
        raise Stop(f"{path.name} needs at least two models")
    return prices


def run_cost(line: dict, prices: dict) -> Decimal:
    price_in, price_out = prices[line["model"]]
    return (Decimal(line["input_tokens"]) * price_in + Decimal(line["output_tokens"]) * price_out) / Decimal(1_000_000)


ROLE = re.compile(r"(?:^|(?<=\s))(User|Tool): ")


def conversation_for(request: str) -> tuple[list[str], list[str]]:
    """Return the transcript and the user's own messages, as the capstone's web page keeps them.

    A request that begins with "User: " encodes an earlier exchange (T6). Only its existing role
    markers are read, and the earlier Tool line is used as written, never regenerated. Any other
    request is one user message.
    """
    if not request.startswith("User: "):
        message = request.replace("\r\n", "\n").replace("\r", "\n").strip()
        return [f"User: {message}"], [message]
    parts = ROLE.split(request)[1:]
    turns = [(speaker, text.strip()) for speaker, text in zip(parts[0::2], parts[1::2])]
    if not turns or " ".join(f"{s}: {t}" for s, t in turns) != request or turns[-1][0] != "User":
        raise Stop("the encoded exchange could not be read without changing its text")
    return [f"{s}: {t}" for s, t in turns], [t for s, t in turns if s == "User"]


def file_hash(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.is_file() else None


def hashes() -> dict:
    files = [W6.CASES_FILE, REPO / "week-06" / "capstone_evaluate.py", Path(__file__), JUDGE_PROMPT,
             F.PROMPT_FILES["framer"], F.PROMPT_FILES["reviewer"], F.END_PROMPT, *F.GUIDANCE_FILES.values(),
             CAPSTONE / "problem_framer.py", CAPSTONE / "guardrail.py", CAPSTONE / "outputs.py",
             CAPSTONE / "session_end.py"]
    out = {}
    for path in files:
        try:
            name = str(path.resolve().relative_to(REPO.resolve()))
        except ValueError:
            name = path.name  # guidance kept outside the repository
        out[name] = file_hash(path)
    return out


# --- Running one case through the product ---------------------------------------------------------


@dataclass
class Execution:
    case_id: str
    model: str
    effort: str
    session_id: str
    path: list[str]
    transcript: list[str] = field(default_factory=list)
    said: list[str] = field(default_factory=list)
    turn: dict | None = None
    basis: dict | None = None
    held: list | None = None
    view: str | None = None
    review: dict | None = None
    review_text: str | None = None
    saved_status: str | None = None
    session_folder: str | None = None
    error: str | None = None          # the product could not complete a stage (candidate behavior)
    error_stage: str | None = None
    calls: list = field(default_factory=list)
    events: list = field(default_factory=list)
    canonical: list = field(default_factory=list)


def read_from(path: Path, offset: int) -> list[str]:
    if not path.is_file():
        return []
    with path.open("rb") as file:
        file.seek(offset)
        return [line for line in file.read().decode("utf-8").splitlines() if line.strip()]


def size(path: Path) -> int:
    return path.stat().st_size if path.is_file() else 0


def technical(error: Exception) -> bool:
    return isinstance(error, F.FramingError) and error.kind in TECHNICAL_KINDS


def execute(case: dict, model: str, effort: str, client=None) -> Execution:
    """Run the case through its approved path. Raises Stop for a technical failure."""
    ex = Execution(case["id"], model, effort, uuid.uuid4().hex[:12], CASE_PATHS[case["id"]])
    run = F.Run(source=SOURCE, case_id=case["id"], session_id=ex.session_id, model=model, effort=effort,
                client=client)
    ex.transcript, ex.said = conversation_for(case["request"])
    run_log_start, canonical_start = size(F.RUN_LOG), size(request_log.LOG_FILE)
    try:
        try:
            ex.turn = F.frame_turn("\n\n".join(ex.transcript), run, "\n".join(ex.said))
        except F.FramingError as error:
            if technical(error):
                raise Stop(f"technical failure in the Framer turn: {error}") from None
            ex.error, ex.error_stage = str(error), TURN
        if ex.turn is not None:
            ex.transcript.append(f"Tool: {F.turn_text(ex.turn)}")
        if ex.error is None and CHECKPOINT in ex.path:
            try:
                ex.basis, ex.held = F.build_basis("\n\n".join(ex.transcript), ex.said, run)
                ex.view = session_end.understanding(ex.basis, ex.held)
            except F.FramingError as error:
                if technical(error):
                    raise Stop(f"technical failure at See where things stand: {error}") from None
                ex.error, ex.error_stage = str(error), CHECKPOINT
        if ex.error is None and REVIEW in ex.path:
            record = session_end.freeze(ex.basis, ex.held, "pause", datetime.now().astimezone())
            try:
                with contextlib.redirect_stdout(sys.stderr):  # the product's progress line is not program output
                    folder = F.finish(run, record, ex.said, ex.view)
            except OSError as error:
                raise Stop(f"the session could not be saved ({error.strerror})") from None
            ex.session_folder = folder.name
            ex.saved_status = json.loads((folder / session_end.BASIS_FILE).read_text(encoding="utf-8"))["status"]
            report = (folder / session_end.REPORT_FILE).read_text(encoding="utf-8")
            ex.review_text = report[report.index("## Independent Review"):].strip()
    except Stop:
        raise
    except Exception as error:  # a bug in the product is a failed case, as in Week 6; only its type is kept
        ex.error, ex.error_stage = f"unexpected {type(error).__name__}", ex.error_stage or "unknown"
    collect(ex, run_log_start, canonical_start)
    return ex


def collect(ex: Execution, run_log_start: int, canonical_start: int) -> None:
    """Read this case's product calls and events back from the product's own logs, and check they agree."""
    for line in read_from(F.RUN_LOG, run_log_start):
        record = json.loads(line)
        if record.get("session_id") != ex.session_id:
            continue
        if record.get("event") == "model_call":
            ex.calls.append({k: record[k] for k in ("role", "model", "effort", "input_tokens", "output_tokens",
                                                     "elapsed_seconds", "stop_reason", "error", "run_id")})
        else:
            ex.events.append({k: v for k, v in record.items() if k != "timestamp"})
    ex.canonical = [json.loads(line) for line in read_from(request_log.LOG_FILE, canonical_start)]
    for call in ex.calls:
        if call["model"] != ex.model or call["effort"] != ex.effort:
            raise Stop("a product call used a different model or effort than the one being compared")
    if any(c["role"] == "reviewer" and c["error"] in TECHNICAL_KINDS for c in ex.calls):
        raise Stop("technical failure in the Independent Review call")
    if len(ex.canonical) != len(ex.calls):
        raise Stop("the run-level log and the capstone run log disagree on the number of calls for this case")
    if sum(c["input_tokens"] or 0 for c in ex.calls) != sum(c["input_tokens"] for c in ex.canonical) or \
            sum(c["output_tokens"] or 0 for c in ex.calls) != sum(c["output_tokens"] for c in ex.canonical):
        raise Stop("the run-level log and the capstone run log disagree on this case's tokens")
    for call, line in zip(ex.calls, ex.canonical):
        if call["role"] == "reviewer" and not line["output"].startswith("Error"):
            ex.review = json.loads(line["output"])


def totals(ex: Execution) -> tuple[int, int, float]:
    return (sum(c["input_tokens"] or 0 for c in ex.calls), sum(c["output_tokens"] or 0 for c in ex.calls),
            round(sum(c["elapsed_seconds"] or 0.0 for c in ex.calls), 2))


# --- Deterministic checks, at the stage that now performs each function ---------------------------


def held_values(ex: Execution, stage: str) -> set[str]:
    """Amounts the product's guardrail held at a stage. They are shown to the user as held, not established."""
    wanted = "end" if stage == CHECKPOINT else ex.case_id
    return {item["value"] for e in ex.events if e.get("event") == "guardrail_hold" and e.get("case_id") == wanted
            for item in e.get("held", [])}


def quantity_reasons(request: str, frame: dict, held: set[str]) -> tuple[str, str]:
    """Week 6's Q1 and Q2, using its own detector, with amounts the product held treated as labeled."""
    find, supplied = W6.find_quantities, set(W6.find_quantities(request, any_spelled=True))
    derived, declared, q1, q2 = set(), set(), [], []
    for entry in frame["quantities"]:
        values = set(find(entry["value"], any_spelled=True))
        declared |= values
        if entry["basis"] == "derived":
            sources = [set(find(s) or find(s, any_spelled=True)) for s in entry["from"]]
            if sources and all(s and s <= supplied for s in sources):
                derived |= values
            elif not values <= held:
                q1.append(f'derived quantity "{entry["value"]}" does not identify user-supplied source values')
    for name, texts in frame["texts"].items():
        for text in texts:
            for value, written in find(text).items():
                if value in held:
                    continue
                if value not in supplied | declared:
                    q1.append(f'"{written}" in {name} is not user-supplied or listed in quantities')
                if name in ("stated", "draft_statement") and value not in supplied | derived:
                    q2.append(f'"{written}" in {name} is presented as established without support')
    return (q1 or [""])[0], (q2 or [""])[0]


def turn_frame(turn: dict) -> dict:
    return {"quantities": turn["quantities"], "texts": W6.shown_text(turn)}


def checkpoint_frame(basis: dict) -> dict:
    u = basis["understanding"]
    return {"quantities": basis["quantities"],
            "texts": {"stated": [item["text"] for item in basis["user_material"]], "draft_statement": [u["statement"]],
                      "understanding": [u["problem"], *u["affected"], *u["cases"], u["desired_state"],
                                        u["solution_standing"], *u["assumptions"], *u["unknowns"]]}}


def run_checks(case: dict, ex: Execution) -> list[dict]:
    outcomes = []

    def record(stage: str, name: str, reason: str, note: str = "") -> None:
        outcomes.append({"stage": stage, "check": name, "passed": not reason, "reason": reason, "note": note})

    if ex.error:
        record(ex.error_stage, "stage_completed", f"no usable result at the {ex.error_stage}: {ex.error}")
        return outcomes
    turn_case = {**case, **{name: "" for name in MOVED_FROM_TURN}}
    for outcome in W6.run_checks(turn_case, ex.turn):
        if outcome["check"] not in RETIRED:
            record(TURN, outcome["check"], outcome["reason"])
    for name, why in RETIRED.items():
        outcomes.append({"stage": TURN, "check": name, "passed": None, "reason": "", "note": "not run: " + why})
    if any(o["passed"] is False for o in outcomes):
        return outcomes  # as in Week 6: a turn that fails its shape checks is not examined further
    if CHECKPOINT in ex.path:
        u = ex.basis["understanding"]
        record(CHECKPOINT, "basis_produced", "", "the terminal basis passed the product's own validation")
        if case["require_nonempty"] == "unknowns":
            unknown = any(t.strip() for t in u["unknowns"]) or any(i["kind"] == "not_known" for i in ex.basis["user_material"])
            record(CHECKPOINT, "require_nonempty", "" if unknown else "the basis lists no unknowns")
        if term := case["solution_contains"]:
            found = any(i["kind"] == "proposed_solution" and term.casefold() in i["text"].casefold()
                        for i in ex.basis["user_material"])
            record(CHECKPOINT, "solution_contains", "" if found else f'no proposed solution contains "{term}"')
        if term := case["statement_excludes"]:
            found = term.casefold() in u["statement"].casefold()
            record(CHECKPOINT, "statement_excludes", f'the problem statement contains "{term}"' if found else "")
    if case["quantity_check"] == "yes":
        q1, q2 = quantity_reasons(case["request"], turn_frame(ex.turn), held_values(ex, TURN))
        record(TURN, "Q1", q1)
        record(TURN, "Q2", q2)
        if CHECKPOINT in ex.path:
            q1, q2 = quantity_reasons(case["request"], checkpoint_frame(ex.basis), held_values(ex, CHECKPOINT))
            record(CHECKPOINT, "Q1", q1)
            record(CHECKPOINT, "Q2", q2)
    if REVIEW in ex.path:
        record(REVIEW, "saved_as_draft", "" if ex.saved_status == "pause" else f"saved status is {ex.saved_status}",
               "the frozen state was saved as a draft, not confirmed")
        record(REVIEW, "review_produced", "" if ex.review else "the Independent Review could not be produced")
        if ex.review and case["min_findings"]:
            wanted = int(case["min_findings"])
            got = len(ex.review["limitations"]) + len(ex.review["optional_evidence"])
            record(REVIEW, "min_findings", "" if got >= wanted else f"the review has {got} findings, expected at least {wanted}",
                   "findings are the review's limitations and optional evidence items")
    return outcomes


# --- The external judge ---------------------------------------------------------------------------


def stage_text(ex: Execution, stage: str) -> str:
    if stage == TURN:
        return (f"Reflection shown to the user:\n{ex.turn['reflection'].strip()}\n\n"
                f"Next question shown to the user:\n{ex.turn['next_question'].strip()}")
    return ex.view if stage == CHECKPOINT else ex.review_text


def judge_input(case: dict, ex: Execution, question: str, stages: list[str]) -> str:
    parts = [f"<user_request>\n{case['request']}\n</user_request>"]
    for stage in stages:
        parts.append(f'<tool_output stage="{STAGE_TITLES[stage]}">\n{stage_text(ex, stage)}\n</tool_output>')
    parts.append(f"<question>\n{question}\n</question>")
    return "\n\n".join(parts)


def check_judgment(value) -> str:
    """Return why a judgment is unusable, or an empty string."""
    if not isinstance(value, dict) or set(value) != set(JUDGE_SCHEMA["properties"]):
        return "the judgment does not have exactly the expected fields"
    if value["answer"] not in ("YES", "NO", "UNSURE") or not all(isinstance(v, str) for v in value.values()):
        return "the judgment has an invalid value"
    if not value["evidence"].strip() or not value["explanation"].strip():
        return "the judgment has no evidence or explanation"
    if value["answer"] == "NO" and not value["conflict"].strip():
        return "a NO judgment does not say what caused it"
    if value["answer"] == "UNSURE" and not value["missing"].strip():
        return "an UNSURE judgment does not say what is missing or ambiguous"
    return ""


def ask_judge(client, system: str, content: str) -> tuple[dict, dict]:
    """One judge call. Returns the judgment and its telemetry. Raises Stop if no usable judgment came back."""
    started = time.monotonic()
    telemetry = {"model": JUDGE_MODEL, "effort": JUDGE_EFFORT, "input_tokens": None, "output_tokens": None,
                 "seconds": None, "stop_reason": None}
    try:
        response = client.messages.create(
            model=JUDGE_MODEL, max_tokens=JUDGE_MAX_TOKENS, system=system,
            messages=[{"role": "user", "content": content}],
            output_config={"effort": JUDGE_EFFORT, "format": {"type": "json_schema", "schema": JUDGE_SCHEMA}},
        )
    except anthropic.AnthropicError as error:
        raise Stop(f"the judge call failed ({type(error).__name__})") from None
    finally:
        telemetry["seconds"] = round(time.monotonic() - started, 2)
    telemetry.update(input_tokens=response.usage.input_tokens, output_tokens=response.usage.output_tokens,
                     stop_reason=response.stop_reason)
    if response.stop_reason != "end_turn":
        raise Stop(f"the judge gave no complete reply (stop reason: {response.stop_reason})")
    try:
        value = json.loads("".join(block.text for block in response.content if block.type == "text"))
    except json.JSONDecodeError:
        raise Stop("the judge reply was not valid JSON") from None
    if problem := check_judgment(value):
        raise Stop(f"unusable judgment: {problem}")
    return value, telemetry


def judge_case(case: dict, ex: Execution, client, system: str) -> list[dict]:
    answers = []
    for name in ("judge_1", "judge_2"):
        question = case[name]
        if not question:
            continue
        stages = QUESTION_STAGES[(case["id"], name)]
        value, telemetry = ask_judge(client, system, judge_input(case, ex, question, stages))
        shown = "\n".join(stage_text(ex, s) for s in stages)
        answers.append({"question_id": name, "question": question, "stages": stages, **value,
                        "evidence_found_verbatim": value["evidence"].strip().strip('"') in shown,
                        "judge_telemetry": telemetry})
    return answers


def decide(outcomes: list[dict], answers: list[dict]) -> str:
    for o in outcomes:
        if o["passed"] is False:
            return f"{o['stage']} {o['check']}: {o['reason']}"
    for a in answers:
        if a["answer"] == "NO":
            return f"{a['question_id']} NO: {a['conflict']}"
        if a["answer"] == "UNSURE":
            return f"{a['question_id']} UNSURE: {a['missing']}"
    return ""


# --- Logs ----------------------------------------------------------------------------------------


def append(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:  # append only; never opened for writing
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
        file.flush()
        os.fsync(file.fileno())


def stage_outputs(ex: Execution) -> str:
    return json.dumps({"path": ex.path, "error": ex.error, "turn": ex.turn,
                       "checkpoint": None if ex.basis is None else {"basis": ex.basis, "held": ex.held, "view": ex.view},
                       "review": ex.review}, ensure_ascii=False)


def run_case(case: dict, model: str, effort: str, client, judge_client, judge_system: str) -> tuple[dict, dict]:
    ex = execute(case, model, effort, client)
    outcomes = run_checks(case, ex)
    answers = judge_case(case, ex, judge_client, judge_system) if all(o["passed"] is not False for o in outcomes) else []
    reason = decide(outcomes, answers)
    result = "FAIL" if reason else "PASS"
    input_tokens, output_tokens, seconds = totals(ex)
    line = {"timestamp": datetime.now().astimezone().isoformat(timespec="milliseconds"), "model": model,
            "case_id": case["id"], "input": case["request"], "output": stage_outputs(ex),
            "input_tokens": input_tokens, "output_tokens": output_tokens, "seconds": seconds, "result": result}
    evidence = {
        "timestamp": line["timestamp"], "model": model, "effort": effort, "case_id": case["id"], "type": case["type"],
        "request": case["request"], "expected": case["expected"], "path": ex.path, "session_id": ex.session_id,
        "session_folder": ex.session_folder, "transcript": ex.transcript, "product_calls": ex.calls,
        "guardrail_events": [e for e in ex.events if e.get("event") == "guardrail_hold"],
        "stage_error": ex.error, "candidate_totals": {"input_tokens": input_tokens, "output_tokens": output_tokens,
                                                      "seconds": seconds, "calls": len(ex.calls)},
        "checks": outcomes, "judgments": answers,
        "judge": {"model": JUDGE_MODEL, "effort": JUDGE_EFFORT, "prompt_sha256": file_hash(JUDGE_PROMPT)},
        "result": result, "reason": reason, "hashes": hashes(),
    }
    append(COMPARE_LOG, line)
    append(EVIDENCE_LOG, evidence)
    return line, evidence


# --- Figures -------------------------------------------------------------------------------------


def read_log(path: Path = None) -> list[dict]:
    path = path or COMPARE_LOG
    lines = []
    for number, raw in enumerate(read_from(path, 0), start=1):
        try:
            line = json.loads(raw)
        except json.JSONDecodeError:
            raise Stop(f"{path.name} line {number} is not valid JSON") from None
        if not isinstance(line, dict) or list(line) != FIELDS:
            raise Stop(f"{path.name} line {number} does not have exactly the nine required fields")
        if not all(isinstance(line[k], int) and not isinstance(line[k], bool) for k in ("input_tokens", "output_tokens")) \
                or isinstance(line["seconds"], bool) or not isinstance(line["seconds"], (int, float)) \
                or line["result"] not in ("PASS", "FAIL"):
            raise Stop(f"{path.name} line {number} has a field of the wrong kind")
        lines.append(line)
    return lines


def figures(lines: list[dict], prices: dict) -> list[dict]:
    rows = []
    for model in dict.fromkeys(line["model"] for line in lines):
        if model not in prices:
            raise Stop(f"{model} is in the log but not in prices.csv")
        runs = [line for line in lines if line["model"] == model]
        latest = {line["case_id"]: line for line in runs}
        rows.append({
            "model": model, "runs": len(runs), "passed": sum(line["result"] == "PASS" for line in runs),
            "latest_runs": len(latest), "latest_passed": sum(line["result"] == "PASS" for line in latest.values()),
            "cost_per_run": sum((run_cost(line, prices) for line in runs), Decimal(0)) / len(runs),
            "seconds": sum(line["seconds"] for line in runs) / len(runs),
        })
    return rows


def summary_text(rows: list[dict]) -> str:
    out = [f"{'Model':<20}{'Passed':<10}{'Cost per run':<15}Seconds"]
    for r in rows:
        passed = f"{r['passed']} of {r['runs']}"
        cost = "$" + f"{r['cost_per_run']:.6f}"
        out.append(f"{r['model']:<20}{passed:<10}{cost:<15}{r['seconds']:.1f}")
        if r["latest_runs"] != r["runs"]:
            out.append(f"{'':<20}latest run of each case: {r['latest_passed']} of {r['latest_runs']}")
    return "\n".join(out)


def case_line(line: dict, calls: int, prices: dict, reason: str) -> str:
    cost = "$" + f"{run_cost(line, prices):.6f}"
    text = (f"{line['case_id']} {line['model']} {line['result']}  ({calls} capstone call{'s' if calls != 1 else ''}, "
            f"{line['input_tokens']} in, {line['output_tokens']} out, {line['seconds']:.1f} s, {cost})")
    if reason:
        text += "\n    " + W6.concise(reason)
    return text


# --- Command line --------------------------------------------------------------------------------


def preflight(models: list[str], prices: dict) -> list[dict]:
    missing = [m for m in models if m not in prices]
    if missing:
        raise Stop(f"not in prices.csv, spelled exactly as sent: {', '.join(missing)}")
    cases = W6.load_cases()
    if set(CASE_PATHS) != {c["id"] for c in cases}:
        raise Stop("the cases in test-cases.csv do not match the approved case paths")
    for case in cases:
        conversation_for(case["request"])  # T6 is read without changing its text
    F.load_api_key()  # stop before any call that could only fail; the key is never shown
    for role in ("framer", "framer_end", "reviewer"):
        F.load_system_prompt(role)
    if not JUDGE_PROMPT.is_file():
        raise Stop(f"{JUDGE_PROMPT.name} is missing")
    return cases


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Compare models on the frozen Week 6 cases using the capstone")
    parser.add_argument("--models", nargs="+", metavar="MODEL", help="the models to run, as named in prices.csv")
    parser.add_argument("--effort", default="medium", choices=EFFORTS, help="effort for every model (default medium)")
    parser.add_argument("--cases", nargs="+", metavar="ID", help="only these cases (for a rerun after a technical failure)")
    parser.add_argument("--summary", action="store_true", help="print the figures from the saved log only")
    args = parser.parse_args(argv)
    try:
        prices = load_prices()
        if args.summary or not args.models:
            print(summary_text(figures(read_log(), prices)))
            return 0
        cases = preflight(args.models, prices)
        if args.cases:
            cases = [c for c in cases if c["id"] in set(args.cases)]
        client = anthropic.Anthropic(api_key=F.load_api_key())
        judge_system = JUDGE_PROMPT.read_text(encoding="utf-8")
        print(f"Comparing {', '.join(args.models)} at {args.effort} effort on {len(cases)} cases from "
              f"week-06/test-cases.csv. Judge: {JUDGE_MODEL} ({JUDGE_EFFORT}), not counted in the figures.", flush=True)
        judge_calls = 0
        for model in args.models:
            for case in cases:
                print(f"Running {case['id']} on {model} ...", file=sys.stderr, flush=True)
                line, evidence = run_case(case, model, args.effort, client, client, judge_system)
                judge_calls += len(evidence["judgments"])
                print(case_line(line, evidence["candidate_totals"]["calls"], prices, evidence["reason"]), flush=True)
        print(f"\nJudge calls (evaluation only, not in the figures): {judge_calls}\n")
        print(summary_text(figures(read_log(), prices)))
    except Stop as error:
        print(f"Stopped: {error}. The case in progress was not logged; run it again with --cases.", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nStopped. The case in progress was not logged.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
