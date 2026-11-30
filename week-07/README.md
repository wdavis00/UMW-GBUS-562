# Week 7 preparation (not a submission)

- Created on 2026-11-29, **before the Canvas Week 7 assignment was available**, from the Week 7 lecture only.
- **Not the Week 7 submission.** Nothing here answers a rubric item. The Canvas assignment is authoritative: once it is out, this folder is reconciled against it item by item, and only what it asks for is changed or added.
- The lecture's optional Ridgeway exercise was intentionally **not** reproduced.
- The capstone application is **unchanged** (application code `7d80c33`, evidence through `8c557c2`). Nothing here is imported by the application, and nothing here calls a model.

## What is here

| Path | Purpose |
|---|---|
| `measurement-inventory.md` | What the finished application already records, and the gaps |
| `analysis/evidence.py` | Loads the run-level log into normalized model/API calls; rejects malformed evidence; reads terminal outcomes from saved session folders |
| `analysis/pricing.py` | Loads an external, sourced price file; call cost; a missing price is reported as missing, never zero |
| `analysis/sessions.py` | Per-call cost; aggregation of calls into complete framing sessions; refuses a session that mixes models or efforts |
| `analysis/functional.py` | Evaluator-recorded functional results (acceptable, failures, material or not, human handling, evidence) |
| `analysis/compare.py` | Descriptive comparison of **any number** of candidates (model and effort); functional results first; no score |
| `analysis/business.py` | Failure-cost, human-alternative, cost-per-successful-outcome and period-total arithmetic; every input needs a source |
| `analysis/report.py` | Command line: tables and optional JSON from saved evidence |
| `templates/` | Empty price, functional-results and business-assumption templates |
| `analysis/tests/` | Deterministic tests on synthetic fixtures (invented models `model-a`/`-b`/`-c`, invented prices) |

## Terms

- **Model/API call:** one request sent to a model and its one returned response.
- **Conversational turn:** one user message followed by the Framer's response. In the current product this is one `framer` call.
- **Complete framing session:** the whole user-facing job, from the opening message through the terminal basis (`framer_end`) and, when completed, the Independent Review (`reviewer`) and saved outputs. It always contains several calls.
- **Evaluation cycle:** a collection of sessions or tests used to evaluate one or more models.

The source log's `run_id` field names one handled request; the code calls it `request_id` and does not use "run" for anything else.

Performance is read in four kinds, never reduced to speed:
- **functional:** acceptability, material failures by type, fidelity, uncertainty and correction handling, output quality (recorded by an evaluator);
- **runtime:** calls, turns and model wait per session;
- **economic:** tokens and API cost per session, and failure, rework or human-alternative cost where justified;
- **overall fit:** a judgment over all of the above.

Functional results come first. Telemetry is mainly a differentiator when candidates are functionally acceptable and comparable. There is no scoring formula.

## Cost arithmetic

- call cost = input tokens × input price + output tokens × output price (per the file's unit);
- complete-session API cost = the sum of every call's cost in the session;
- mean cost per session and mean cost per call are reported separately and never substituted for each other;
- failed calls count as calls and wait time; a failed call with no reported usage adds no tokens and marks the session's usage incomplete;
- cost per successful outcome = (the per-session costs that apply) ÷ observed success rate;
- a period total is calculated only from a supplied, sourced volume.

## Use (later, with real evidence)

```
cd week-07
../.venv/bin/python -m analysis.report --calls <run-log.jsonl> --prices <verified-prices.json> \
    --functional <results.json> --sessions-dir ../capstone/sessions --source <name>
../.venv/bin/python -m unittest discover -s analysis/tests -t .
```

The run-level log and session folders are private and stay outside the repository; pass their paths.

## Deliberately not decided here

- No real prices, labor rates, occupations, burden factors or volumes.
- No candidate models and no fixed candidate count.
- No sample size, repeat count, statistical method or variance threshold. The tools accept more sessions without change.
- No T1–T9 requirement; the historical Week 6 evaluator's known incompatibility with the current product remains a documented issue only.
- SC-01 is untouched and may or may not be used; Canvas decides.

## Model routing

Using different models for different call roles (turn, basis, review) is recorded only as an optimization concept from the lecture. It is **not** implemented. The product uses one configured model and effort for the whole session, and the analysis treats a session that mixes models as an error. Routing becomes relevant only if later evidence gives a reason.
