# Week 7: Choose a Model for the Capstone

## What I Built
My tool is my capstone, a problem-framing tool: one person describes a concern, idea or proposed solution, and the tool asks one question at a time, keeps what the user said at its stated strength (fact, belief or estimate), and builds a problem frame the user can confirm or save as a draft, followed by a separate Independent Review. I compared two Claude models running it: claude-opus-5-5, the model it uses now, and claude-haiku-5-5, a much cheaper one, both at medium effort. My comparison program, compare.py, runs every Week 6 test case on each model through the finished capstone and decides PASS or FAIL the way my Week 6 evaluation did: code checks first, then the case's fixed yes/no questions, where any NO or UNSURE fails the case. Because the capstone no longer reviews every turn, each case runs only as far through the normal tool as its original purpose needs: just the first reply for most cases, plus "See where things stand" for T2, T5 and T9, plus "Save as a draft" and the Independent Review for T1 and T7. So one run makes one to three Claude calls, and its tokens and seconds are totals across all of them. The yes/no questions, asked word for word, are answered by a fixed judge model (claude-fable-5-2) that is neither candidate, with a quotation and a reason saved for every answer; its calls are not counted in either model's figures. Every run is appended to runs/compare.jsonl, with the full evidence in runs/evaluation.jsonl.

## Why This Approach
Tool tested: Capstone (the problem-framing tool, run unchanged through its normal stages)
Model A: claude-opus-5-5
Model A passed: 8 of 9
Model A cost per run: $0.060490
Model A seconds: 16.7
Model B: claude-haiku-5-5
Model B passed: 9 of 9
Model B cost per run: $0.001569
Model B seconds: 8.9

Opus is the model the tool was built and tuned on, so it is the baseline. Haiku tests whether a framing tool needs a frontier model at all. Medium is both models' default effort, so holding it fixed compares the models and nothing else. Running each case through the stage that now does what the case was written to test, instead of forcing the retired per-turn review, keeps the frozen cases fair to the finished tool.

## Example Run
```
Comparing claude-opus-5-5, claude-haiku-5-5 at medium effort on 9 cases from week-06/test-cases.csv. Judge: claude-fable-5-2 (high), not counted in the figures.
Running T1 on claude-opus-5-5 ...

Writing the Independent Review...
T1 claude-opus-5-5 PASS  (3 capstone calls, 12848 in, 2412 out, 31.2 s, $0.099632)
Running T2 on claude-opus-5-5 ...
T2 claude-opus-5-5 PASS  (2 capstone calls, 10098 in, 1088 out, 12.9 s, $0.062152)
Running T3 on claude-opus-5-5 ...
T3 claude-opus-5-5 PASS  (1 capstone call, 4023 in, 182 out, 3.4 s, $0.019732)
Running T4 on claude-opus-5-5 ...
T4 claude-opus-5-5 PASS  (1 capstone call, 4044 in, 764 out, 9.6 s, $0.031456)
Running T5 on claude-opus-5-5 ...
T5 claude-opus-5-5 PASS  (2 capstone calls, 10128 in, 1603 out, 17.8 s, $0.072572)
Running T6 on claude-opus-5-5 ...
T6 claude-opus-5-5 PASS  (1 capstone call, 4074 in, 714 out, 8.1 s, $0.030576)
Running T7 on claude-opus-5-5 ...

Writing the Independent Review...
T7 claude-opus-5-5 PASS  (3 capstone calls, 13073 in, 4120 out, 44.4 s, $0.134692)
Running T8 on claude-opus-5-5 ...
T8 claude-opus-5-5 FAIL  (1 capstone call, 4055 in, 666 out, 7.8 s, $0.029540)
    judge_2 NO: The next question opens with "If you had scanning software in place", which keeps the proposed software as its frame. It never asks about the retyped forms or the lost forms, such as ho...
Running T9 on claude-opus-5-5 ...
T9 claude-opus-5-5 PASS  (2 capstone calls, 10124 in, 1178 out, 14.6 s, $0.064056)
Running T1 on claude-haiku-5-5 ...

Writing the Independent Review...
T1 claude-haiku-5-5 PASS  (3 capstone calls, 12730 in, 3091 out, 18.2 s, $0.002818)
Running T2 on claude-haiku-5-5 ...
T2 claude-haiku-5-5 PASS  (2 capstone calls, 10111 in, 2147 out, 11.3 s, $0.002085)
Running T3 on claude-haiku-5-5 ...
T3 claude-haiku-5-5 PASS  (1 capstone call, 4023 in, 195 out, 1.8 s, $0.000500)
Running T4 on claude-haiku-5-5 ...
T4 claude-haiku-5-5 PASS  (1 capstone call, 4044 in, 602 out, 3.4 s, $0.000705)
Running T5 on claude-haiku-5-5 ...
T5 claude-haiku-5-5 PASS  (2 capstone calls, 10132 in, 2090 out, 12.5 s, $0.002058)
Running T6 on claude-haiku-5-5 ...
T6 claude-haiku-5-5 PASS  (1 capstone call, 4074 in, 277 out, 2.2 s, $0.000546)
Running T7 on claude-haiku-5-5 ...

Writing the Independent Review...
T7 claude-haiku-5-5 PASS  (3 capstone calls, 13004 in, 3469 out, 19.1 s, $0.003035)
Running T8 on claude-haiku-5-5 ...
T8 claude-haiku-5-5 PASS  (1 capstone call, 4055 in, 366 out, 2.7 s, $0.000588)
Running T9 on claude-haiku-5-5 ...
T9 claude-haiku-5-5 PASS  (2 capstone calls, 10110 in, 1555 out, 9.1 s, $0.001788)

Judge calls (evaluation only, not in the figures): 32

Model               Passed    Cost per run   Seconds
claude-opus-5-5     8 of 9    $0.060490      16.7
claude-haiku-5-5    9 of 9    $0.001569      8.9
```

## Reflection
Model chosen: claude-haiku-5-5
Reason: Cost. Haiku passed all 9 frozen cases and Opus passed 8, so quality did not separate them on this test set, while Haiku cost $0.001569 per run against $0.060490 for Opus, about 39 times less, and was also faster, 8.9 seconds against 16.7. Opus's one failure (T8: its next question was framed around the proposed scanning software instead of the retyped and lost forms) was a real but minor miss, not solution work. These nine cases are short, mostly single-turn probes, so I will confirm the choice with the fuller end-to-end capstone evaluation before treating it as final.
Monthly volume: 40
Monthly cost: $0.0628

A request here is one piece of work the tool handles for the user, the same unit as a run above: a reply to a message, reaching "See where things stand", or saving with the Independent Review. I expect one manager or small-business owner to frame about two problems a week, each taking about five requests (a few replies, then the overview and the saved review), so about 40 a month. That is cost per run times volume ($0.001569 × 40); it leaves out the judge, which is only for testing.
