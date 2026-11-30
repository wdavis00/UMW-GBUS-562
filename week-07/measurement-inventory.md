# Measurement already available (no product change)

Pre-assignment preparation, 2026-11-29. Inventory of the finished application (code `7d80c33`).

## Sources

1. **Canonical log**, `capstone/runs/log.jsonl` (public): one line per handled request, exactly seven fields: `timestamp`, `model`, `input`, `output`, `input_tokens`, `output_tokens`, `seconds`. Tokens and seconds are totals over every call made for that request. It has no session id, role or effort.
2. **Run-level diagnostic log**, `Week8/capstone-runs/run-log.jsonl` (private, outside the repository): one line per model/API call with `run_id` (the request), `session_id`, `source`, `case_id`, `role`, `model`, `effort`, `prompt_hash`, `input_tokens`, `output_tokens`, `elapsed_seconds`, `stop_reason` and `error`. It also holds non-call events such as `guardrail_hold` and, in older records, `user_confirm`. Every call is logged, including failures.
3. **Saved session folders**, `capstone/sessions/session-<time>-<session id>/` (git-ignored): `basis.json` (terminal `status`, such as `pause`, and `fingerprint`), the Human Report, the Compact State and the session record.

## Measurable now

| Measure | Source | How |
|---|---|---|
| Model identity | run-level (also canonical) | `model` |
| Effort | run-level | `effort` |
| Call role | run-level | `role`: `framer` (turn), `framer_end` (terminal basis), `reviewer` (Independent Review) |
| Session identity | run-level; session folder name | `session_id` |
| Input and output tokens per call | run-level | `input_tokens`, `output_tokens` |
| Elapsed model wait per call | run-level | `elapsed_seconds` |
| Number of calls per session | run-level | count by `session_id` |
| Conversational turns | run-level | successful `framer` calls in the session |
| Terminal basis calls | run-level | `framer_end` calls (more than one if the user kept refining) |
| Independent Review call | run-level | `reviewer` call |
| Complete-session totals | run-level | sum over the session's calls (`analysis/sessions.py`) |
| Failed calls and their kind | run-level | `error` (`api_error`, `malformed`, `invalid`, `unusable`, ...), `stop_reason` |
| Guardrail holds | run-level | `guardrail_hold` events |
| How far a session got | run-level | reviewed / basis built / framing only |
| Terminal outcome | session folder | `basis.json` `status` |
| Saved outputs | session folder | report, Compact State, basis, session record |

A read-only parse check on 2026-11-29 loaded the current run-level log without error: 186 calls, 2 events, 18 sessions and 36 calls with no session id (older one-turn and diagnostic calls). It is not a result.

## Gaps (recorded, not fixed)

- **Cost** is not recorded anywhere; it is calculated afterward from tokens and a verified price file.
- The canonical log has no session id or role, so per-session and per-role figures come from the run-level log.
- A failed call that got no response has no usage figures.
- Whole-session wall-clock duration (including the user's time) is not recorded. Only model wait is summed, and run-level timestamps are to the second.
- Functional quality is not logged; an evaluator records it separately (`templates/functional-results.template.json`).

No new production logging is proposed.
