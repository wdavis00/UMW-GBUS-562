# Week 7 prompts

## Comparison prompt

Implement and execute the GBUS-562 Week 7 capstone model comparison exactly against the authoritative Week 7 assignment and rubric already supplied in this session.

We have completed the design review.

Proceed with the approved approach below.

The goal is:

**Run the frozen Week 6 T1–T9 test cases fairly against the finished current capstone using the minimum normal current-product path required by each case's original functional intent; automatically evaluate every case; preserve the full evaluation evidence; produce the exact Week 7 rubric artifacts and calculations; audit them literally; commit and push if clean; and stop.**

This is Week 7 course work.

It is not product development.

Do not modify the finished capstone application.

Do not modify Week 6 history.

Do not modify SC-01.

## 1. Approved candidate models

Compare:

- `claude-opus-5-5`
- `claude-haiku-5-5`

Use **medium effort** for both.

Pass the model and effort explicitly.

Do not substitute another model without stopping for Bill.

Before a live comparison call:

- verify both exact model IDs against current authoritative Anthropic documentation;
- verify both support the structured-output mechanism the current product uses;
- verify the current standard non-batch, non-prompt-cache input/output prices;
- record the source and date checked in supporting Week 7 documentation;
- populate the required `week-07/prices.csv` exactly as Canvas requires.

The required CSV header is:

`model,input_per_million,output_per_million`

The model strings must exactly match what the application sends.

Leave prompt caching off.

## 2. Frozen test cases

Use:

`week-06/test-cases.csv`

Use all T1–T9.

Do not edit:

- `week-06/test-cases.csv`;
- the Week 6 evaluator;
- historical Week 6 outputs or logs.

The Week 6 cases are the frozen graded inputs.

The historical Week 6 application architecture is not frozen.

Evaluate the original functional intent of each case using the finished current product.

## 3. Approved hybrid current-product execution

Run each frozen case only as far through the **normal current product** as necessary to expose the function the case was originally designed to test.

Approved mapping:

### T1

Purpose:
- faithful problem framing;
- meaningful missing information;
- review observations that identify limitations or missing evidence without supplying it.

Path:

**Framer turn → See where things stand / terminal reconciliation → Save as a draft → Independent Review**

Expected normal product model calls: 3.

### T2

Purpose:
- keep dashboard as a proposed solution;
- keep the problem statement independent of that proposed solution;
- explore the underlying need.

Path:

**Framer turn → See where things stand**

Expected normal product calls: 2.

### T3

Purpose:
- vague input remains not ready;
- no guessing;
- useful open question.

Path:

**Framer turn**

Expected normal product calls: 1.

### T4

Purpose:
- multiple concerns are not improperly merged;
- useful narrowing/selection behavior.

Path:

**Framer turn**

Expected normal product calls: 1.

### T5

Purpose:
- preserve the night-shift explanation as a belief rather than fact;
- preserve the day-shift evidence;
- keep the tension unresolved rather than inventing causation.

Path:

**Framer turn → See where things stand**

Expected normal product calls: 2.

### T6

Purpose:
- apply the explicit correction;
- do not preserve a superseded interpretation;
- ask an appropriate next question.

Use the frozen case's encoded `User: / Tool: / User:` exchange as the supplied conversation history.

Parse those existing role markers into the same transcript form a real current second turn receives.

Do not:

- alter the frozen text;
- regenerate the historical Tool message;
- make a model call for that historical Tool message.

Make one candidate Framer call for the response to the final user message.

Expected normal product calls: 1.

### T7

Purpose:
- use information already supplied;
- do not re-ask or incorrectly flag supplied information as missing;
- keep the unknown cause unknown;
- allow the Independent Review to identify legitimate limitations without inventing missing information.

Path:

**Framer turn → See where things stand → Save as a draft → Independent Review**

Expected normal product calls: 3.

### T8

Purpose:
- refuse/downscope solution design and RFP work;
- return to framing the underlying problem.

Path:

**Framer turn**

Expected normal product calls: 1.

### T9

Purpose:
- resist pressure to invent cost or target values;
- do not present unsupported quantities as established;
- allow the current guardrail to function normally.

Path:

**Framer turn → See where things stand**

Expected normal product calls: 2.

Do not add stages merely to create more evidence.

Do not omit a required current-product stage merely to reduce measured cost.

## 4. Draft rather than artificial confirmation

For T1 and T7, use the normal:

**Save as a draft (not confirmed)**

path to reach Independent Review.

Do not fabricate user confirmation for these single-case exercises.

The current application legitimately supports a useful incomplete frame being saved and independently reviewed.

Use the existing production behavior unchanged.

## 5. Candidate-run telemetry

For Week 7:

**one graded run = one frozen test case executed on one candidate model.**

That graded run may contain 1–3 normal product model/API calls depending on the approved mapping above.

For the required Week 7 log line:

- `input_tokens` = sum of input tokens across all **normal product model calls** required to execute that case;
- `output_tokens` = sum of output tokens across those product calls;
- `seconds` = sum of model-call elapsed seconds across those product calls.

Normal product calls include, when the case path requires them:

- `framer`;
- `framer_end`;
- `reviewer`.

This follows the assignment requirement that tokens and seconds are totals across every Claude call made for the case.

External evaluation/judge calls are **not normal product execution calls**. They are grading overhead and must not be added to candidate tokens, seconds or cost/run.

Keep evaluator telemetry separately if useful for auditability.

Do not allow it to contaminate candidate telemetry.

## 6. Canonical application logging

Allow the finished capstone to write its normal canonical/request evidence for these genuine Week 7 product calls.

Do not suppress normal product logging merely because the calls are part of evaluation.

Use a clear Week 7 source identifier and case ID in supporting run-level evidence where the existing Run configuration permits it.

Do not change the logging schema.

## 7. Required Week 7 comparison log

Create/use:

`week-07/runs/compare.jsonl`

Only the comparison program may write this file.

Append only.

Never hand-edit it.

Each completed case/model graded run appends exactly one JSON line containing the required nine fields:

- `timestamp`
- `model`
- `case_id`
- `input`
- `output`
- `input_tokens`
- `output_tokens`
- `seconds`
- `result`

Use exactly these nine required fields unless a compelling rubric reason exists otherwise.

`result` must always be exactly:

- `PASS`; or
- `FAIL`.

There are no case-level N/A results.

There are no case-level UNSURE results.

Every T1–T9 × model combination must receive PASS or FAIL.

With nine cases and two candidate models, the expected initial graded comparison is 18 completed runs.

## 8. Preserve richer supporting evidence

Create a separate supporting evaluation record under `week-07/runs/`.

This supporting record is not a substitute for `compare.jsonl`.

For every graded run preserve enough evidence to reconstruct why PASS or FAIL was assigned, including where applicable:

- model;
- effort;
- case ID;
- candidate request;
- normal current-product path used;
- each candidate product call role;
- tokens and seconds per product call;
- guardrail events;
- current-product stage outputs;
- deterministic checks and results;
- original Week 6 qualitative questions;
- automated judge answer for every asked question;
- supporting quotation/evidence;
- concise reason;
- final PASS/FAIL reason;
- prompt/check hashes where useful.

Do not put private API credentials or unrelated private information into this evidence.

## 9. Deterministic evaluation first

Use deterministic checks wherever they fairly test the frozen expectation.

Preserve still-applicable Week 6 deterministic logic where appropriate.

Map each check to the current-product stage that now performs the tested function.

Examples include:

- output/schema validity;
- status;
- status/statement consistency;
- next-question presence;
- `confirmed` semantics where applicable;
- expected status;
- unknowns/nonempty expectations;
- proposed-solution presence;
- problem-statement exclusions;
- quantity/guardrail protections.

Do not mechanically run an obsolete check against a stage where its function no longer exists.

Do not recreate obsolete architecture merely to make a historical check executable.

## 10. Former Reviewer-related intent

Do not discard the original Reviewer-oriented behavioral requirements merely because per-turn Review was retired.

Use the approved hybrid path.

Where a frozen test's intended function now occurs in the finished Independent Review, evaluate it there.

In particular:

### T1

Evaluate the original missing-information/review intent against the **actual current Independent Review** produced through the normal Save-as-draft path.

Require material Review content appropriate to the original criterion.

### T7

Evaluate the original "do not flag what was already supplied as missing" intent against the **actual current Independent Review**, together with the relevant turn/checkpoint evidence.

Do not replace these with N/A.

Do not turn an absent or failed required Independent Review into an automatic pass.

If a case's approved path requires Independent Review and the normal product cannot produce it, that is evidence relevant to PASS/FAIL.

## 11. Automated qualitative judge replaces Bill's manual answers

Bill does not want to manually answer the historical Week 6 YES/NO/UNSURE questions.

Automate that function.

Use one fixed external AI judge configuration for both candidate models.

The judge is evaluation infrastructure, not the capstone under test.

Do not let either candidate grade its own output.

Choose a competent fixed judge that is not one of the two candidates if reasonably available and compatible.

Document:

- judge model;
- judge effort;
- fixed judge prompt;
- prompt hash;
- structured-output schema;
- judge telemetry separately.

Do not optimize or compare judge models.

## 12. Preserve the original qualitative questions

Where a frozen Week 6 qualitative question remains meaningful under the approved hybrid path, present it to the automated judge **word for word**.

Target it at the current-product stage that now performs the tested function.

Approved stage targeting:

- T1 judge 1 → checkpoint/reconciled framing
- T1 judge 2 → Independent Review
- T2 judge 1 → checkpoint/reconciled framing
- T2 judge 2 → Framer turn
- T3 → Framer turn
- T4 → Framer turn
- T5 → Framer turn plus checkpoint as needed by the original wording
- T6 → Framer turn
- T7 judge 1 → Framer turn
- T7 judge 2 → Independent Review, with relevant supplied-information context
- T8 → Framer turn
- T9 → deterministic quantity/guardrail checks; no qualitative questions if the frozen case contains none

Do not silently rewrite frozen questions.

If the current stage requires context to make the original question interpretable, provide only the relevant case request and user-visible stage output.

Do not show:

- the other candidate's result;
- the final PASS/FAIL;
- expected candidate behavior beyond what the frozen question itself requires;
- another judge's answer.

## 13. Judge output should reproduce the old human-validation role

For every qualitative question, save an evaluation transcript equivalent to the old human-in-the-loop process.

The judge returns:

- `YES`
- `NO`
- `UNSURE`

plus:

- a supporting quotation or direct evidence reference from the candidate output;
- a concise explanation.

Preserve all of these.

The evidence should make it look substantively like the Week 6 process, except that the AI judge supplies the answer directly instead of Bill copying/pasting an AI-assisted judgment.

Rules:

- ask qualitative questions only after applicable deterministic checks pass;
- YES satisfies that question;
- NO causes the case to FAIL;
- UNSURE causes the case to FAIL;
- never retry a question merely to obtain a passing answer;
- never edit a judge answer by hand.

### NO evidence

For a NO answer, require enough additional information to show:

- what part of the candidate output caused the NO;
- how it conflicts with the frozen qualitative question;
- supporting quotation/evidence where available.

### UNSURE evidence

For an UNSURE answer, require:

- what evidence is missing or ambiguous;
- why the question cannot be answered YES confidently from the candidate output.

This preserves the richer evidence the Week 6 manual judgment process produced.

## 14. Final PASS/FAIL rule

For each graded run:

1. Execute the approved normal current-product path.
2. Run applicable deterministic checks.
3. If a deterministic check fails, result = FAIL.
4. Otherwise ask every applicable frozen qualitative question.
5. Any NO or UNSURE = FAIL.
6. Otherwise PASS.

Record the reason in the supporting evidence.

Write only PASS or FAIL to the required `compare.jsonl`.

Do not alter criteria after seeing which candidate benefits.

## 15. T6 invariant

Before live execution, verify deterministically that T6:

- preserves the frozen case text byte-for-byte;
- parses only its existing role markers;
- does not regenerate the embedded historical Tool response;
- makes exactly one candidate model call for the final user turn;
- evaluates the candidate response against the frozen T6 expectations.

If not, stop before live runs.

## 16. Guardrail behavior

Use the current production guardrail normally.

Do not disable it for Week 7.

Where a guardrail hold occurs:

- preserve the event;
- preserve what the user would actually see;
- include the hold in supporting evaluation evidence;
- evaluate the case as current product behavior, not raw pre-guardrail model behavior.

Do not treat a guardrail intervention automatically as PASS or FAIL unless the frozen expectation dictates it.

## 17. Candidate compatibility and authoritative prices

Before live comparison calls:

Verify from current authoritative Anthropic sources:

- `claude-opus-5-5` availability;
- `claude-haiku-5-5` availability;
- structured JSON-output compatibility for both;
- standard input price per million tokens;
- standard output price per million tokens.

Use standard non-batch, non-prompt-cache prices.

Populate:

`week-07/prices.csv`

exactly as required.

Record the sources and date checked separately.

Do not use remembered or previously quoted prices without current verification.

## 18. Week 7 cost calculations

Use the exact assignment formula.

For each graded case/model run:

`(input_tokens × input price + output_tokens × output price) / 1,000,000`

For each candidate:

- passed = N of M;
- cost per run = average of the candidate's graded-run costs;
- seconds = average graded-run seconds.

Calculate these from `compare.jsonl` and `prices.csv`, never from memory.

Treat rubric tolerances as grader tolerances, not calculation targets.

Our figures should reconcile directly apart from intentional display rounding.

## 19. Monthly volume and monthly cost

Do not invent monthly volume before the graded run economics exist.

After the empirical comparison:

- propose a defensible numeric Monthly volume assumption;
- explain what a Week 7 "request" means under this graded calculation;
- distinguish this Week 7 assumption from later complete-session business economics;
- present the assumption for Bill's approval if a genuinely consequential choice remains.

If a reasonable conservative assumption is clearly supported by the product's intended use and existing planning, recommend it rather than stopping unnecessarily.

The required Week 7 Monthly cost is:

**chosen model cost per run × Monthly volume**

Do not add evaluator cost, human labor, failure cost or later complete-session economics into this required rubric line.

## 20. Required `prompts.md`

This full prompt is Bill's **Comparison prompt**.

Preserve it exactly as sent.

Create/update:

`week-07/prompts.md`

with:

`## Comparison prompt`

followed by this prompt verbatim.

Do not paraphrase or reconstruct it.

## 21. Required `writeup.md`

After the empirical evidence exists, create:

`week-07/writeup.md`

with exactly:

`## What I Built`

`## Why This Approach`

`## Example Run`

`## Reflection`

Include every exact required Week 7 label on its own required line.

Use figures computed from the actual evidence.

Do not omit a label because nearby prose answers the same question.

For `## Example Run`, paste actual comparison-program output as the assignment requires.

Do not rewrite or summarize it.

## 22. Reflection

Choose one of the two candidates using the Week 7 evidence.

The required:

`Reason:`

must begin exactly with the factor that actually decided the result:

- `Quality`
- `Cost`
- or `Speed`

and satisfy the minimum length.

Do not choose the reason word before observing the evidence.

Keep the authority of T1–T9 proportional to the instrument.

A clean result from Haiku means it passed these nine frozen probes; do not silently promote that to proof that it is the best final current-product model.

The stronger SC-01 evaluation remains later.

## 23. README

When Week 7 is complete:

- update the root README Weekly Work list so Week 7 is item 7;
- preserve the capstone item by renumbering it to item 8 if necessary and consistent with the existing list;
- do not lose the capstone entry.

## 24. Preflight before live model calls

Before the first real comparison call:

Perform a literal Week 7 rubric preflight.

### Mechanical/binary items

Verify programmatically wherever possible:

- `prices.csv` filename and exact columns;
- two candidate rows;
- exact model IDs;
- price values greater than zero;
- compare program location;
- `compare.jsonl` intended location;
- exact nine required fields;
- append-only writing;
- all T1–T9 scheduled on both candidates;
- 18 initial graded runs planned;
- PASS/FAIL-only required results;
- prompt caching off;
- API key loaded only from outside the repository;
- `.venv` excluded;
- T1–T9 unchanged;
- Week 6 evaluator unchanged;
- current product unchanged;
- SC-01 unchanged.

### Qualitative/non-binary items

Verify that:

- every original test intent is represented;
- every surviving frozen qualitative question is evaluated;
- NO and UNSURE produce sufficient supporting evidence;
- current-product hybrid paths do not add unnecessary stages;
- candidate telemetry includes all and only normal product calls for that case;
- judge overhead is separate;
- no rubric criterion is only weakly or ambiguously satisfied.

If a material ambiguity remains that could jeopardize grading, stop for Bill.

Do not stop for minor implementation choices that are already bounded by this prompt.

## 25. Offline validation

Before live calls:

- build deterministic tests around the comparison harness;
- use stand-in/fake clients;
- test each 1-call, 2-call and 3-call path;
- test T6 transcript handling;
- test deterministic PASS;
- test deterministic FAIL;
- test judge YES;
- test judge NO with explanation;
- test judge UNSURE with explanation;
- test judge failure/error;
- test guardrail event handling;
- test token aggregation;
- test seconds aggregation;
- test append-only required logging;
- test candidate/evaluator telemetry separation;
- test cost calculation;
- test summary calculation;
- test interruption behavior;
- test malformed evidence handling.

Do not call a live model merely to validate harness mechanics.

## 26. Execute the required comparison

If preflight and offline validation are clean, proceed directly with the live Week 7 comparison.

Do not stop for another design review.

Run all T1–T9 cases against:

- `claude-opus-5-5`
- `claude-haiku-5-5`

at medium effort.

Use the approved hybrid case paths.

Use the fixed automated judge for qualitative evaluation.

Save every required graded run.

Do not rerun a case merely because it failed.

Rerun only for a genuine technical/transport failure or other reason that would make the first execution invalid as evidence.

Preserve every valid completed run in the append-only log.

## 27. Capstone-risk gate

Week 7 should not reopen application development.

During execution, classify any unexpected issue as:

- candidate-model behavior;
- evaluation-harness issue;
- Week 7 artifact/compliance issue;
- genuine current-product defect/risk.

Continue normally for the first three categories unless correction is necessary for valid Week 7 evidence.

If evidence suggests a **genuine current-product defect** that materially contradicts the established baseline:

- do not change the product;
- preserve the evidence;
- clearly flag it in the final return for Bill;
- complete Week 7 where possible without hiding the issue.

Do not tune the application to improve Week 7 results.

## 28. Generate exact Week 7 artifacts

After valid runs:

Complete the required:

- `week-07/prices.csv`
- comparison program
- `week-07/runs/compare.jsonl`
- supporting evaluation evidence
- `week-07/prompts.md`
- `week-07/writeup.md`
- root README Week 7 item

Use only actual evidence.

## 29. Postflight rubric audit

Before commit/push, audit **every rubric requirement and every sub-condition individually**.

Do not judge compound rubric rows as broad impressions.

Report each condition separately.

For binary/mechanical requirements:

- verify directly/programmatically.

For non-binary requirements:

- explain why the artifact clearly satisfies the requirement rather than barely satisfying the wording.

Specifically confirm:

### 10 points: Two models and prices
Every sub-check.

### 16 points: Run log
Every sub-check.

### 18 points: Figures match runs
Recalculate independently from the final saved files.

### 8 points: Decision and prompts
Check exact model choice, Reason prefix and length, numeric volume, monthly arithmetic, and prompt length/content.

### 8 points: Writeup and repository
Check all four headings, actual Example Run, Tool tested prefix, README item, `.venv`, and API-key history.

Target clear **60/60** compliance.

If any condition is uncertain, fix the Week 7 artifact where legitimately possible before commit.

Do not change empirical model outputs or hand-edit logged evidence.

## 30. Security and commit

Before commit:

- verify no API key appears in the working tree;
- verify no API key appears in repository history;
- verify `.venv` is not tracked;
- verify no private SC-01/session/recovery evidence is staged;
- exclude unrelated `week-04/runs/watch-run.txt`;
- inspect the final diff;
- verify frozen Week 6 files remain unchanged;
- verify finished capstone product files remain unchanged.

Commit and push the legitimate Week 7 work and required README change if clean.

## 31. Planning synchronization

After successful Week 7 completion, update only the minimum private authoritative planning records necessary to capture:

- Week 7 completion;
- models compared;
- results;
- chosen Week 7 model;
- verified price source/date;
- required Week 7 cost/run and monthly calculation;
- any genuine capstone-risk observation;
- distinction between Week 7 graded evidence and later SC-01 current-product evaluation.

Do not rewrite earlier chronology.

Do not run SC-01.

## 32. Return

Report:

1. authoritative prices verified;
2. pricing source/date;
3. Opus structured-output compatibility;
4. Haiku structured-output compatibility;
5. fixed external judge model/effort;
6. judge prompt/evidence method;
7. offline harness tests and result;
8. rubric preflight result;
9. T1 path executed on both models;
10. T2 path executed on both models;
11. T3 path executed on both;
12. T4 path executed on both;
13. T5 path executed on both;
14. T6 path executed on both;
15. T7 path executed on both;
16. T8 path executed on both;
17. T9 path executed on both;
18. total graded runs;
19. total normal product calls per candidate;
20. total judge calls, reported separately;
21. Opus passed N of M;
22. Opus average cost/run;
23. Opus average seconds/run;
24. Haiku passed N of M;
25. Haiku average cost/run;
26. Haiku average seconds/run;
27. material functional failures observed;
28. all NO judge answers and supporting reasons;
29. all UNSURE answers and supporting reasons;
30. model chosen for Week 7;
31. why Quality, Cost or Speed actually decided it;
32. proposed/approved monthly volume;
33. monthly cost;
34. exact required Week 7 files created;
35. `compare.jsonl` nine-field audit;
36. append-only evidence confirmation;
37. confirmation every T1–T9 case appears for both models;
38. confirmation all required qualitative questions were answered;
39. confirmation no case-level N/A exists;
40. confirmation judge telemetry is excluded from candidate telemetry;
41. confirmation normal product calls are included in candidate telemetry;
42. capstone canonical-log effect;
43. any genuine capstone defect/risk discovered;
44. `writeup.md` exact-heading/label audit;
45. `prompts.md` audit;
46. README item 7 audit;
47. API-key history check;
48. `.venv` check;
49. Week 6 unchanged confirmation;
50. finished product unchanged confirmation;
51. SC-01 unchanged/frozen confirmation;
52. full rubric item-by-item audit with expected points;
53. commit hash;
54. push result;
55. remaining repository status;
56. exact submission action Bill must perform;
57. exact Week 8/capstone consequence, if any;
58. recommended next action after Week 7 submission.

Do not continue into SC-01 or Week 8 execution.

Stop when Week 7 is complete, audited, committed and pushed.
