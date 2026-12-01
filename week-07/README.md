# Week 7: Choose a Model for the Capstone

The Week 7 applied task: the capstone's frozen Week 6 test cases run on two Claude models, with every run saved, each model's pass count, cost per run and speed worked out, and a model chosen with its monthly cost.

| File | What it is |
|---|---|
| [writeup.md](writeup.md) | The write-up: models, figures, example run, choice and monthly cost |
| [compare.py](compare.py) | The comparison program |
| [prices.csv](prices.csv) | Standard input and output prices per million tokens for the two models |
| [pricing-sources.md](pricing-sources.md) | Where the prices and model details were checked, and when |
| [runs/compare.jsonl](runs/compare.jsonl) | The run log: one line per case per model, nine fields, appended only by compare.py |
| [runs/evaluation.jsonl](runs/evaluation.jsonl) | Full evidence for every run: stages, capstone calls, checks, judge answers and reasons |
| [judge-prompt.md](judge-prompt.md) | The fixed prompt for the judge model that answers the frozen yes/no questions |
| [prompts.md](prompts.md) | The comparison prompt I gave Claude Code |
| [tests/](tests/) | Offline tests for compare.py with stand-in clients (no model calls) |
| [analysis/](analysis/), [measurement-inventory.md](measurement-inventory.md) | Earlier preparation: session-level cost analysis for later capstone work. Not used for the Week 7 figures. |

## Run it

From the repository root, with the API key in `API-Key.txt` (or `APIKey.txt`) in the folder above the repository:

```
.venv/bin/python week-07/compare.py --models claude-opus-5-5 claude-haiku-5-5 --effort medium
.venv/bin/python week-07/compare.py --summary
.venv/bin/python -m unittest discover -s week-07/tests
```

The capstone itself is unchanged. The comparison calls it through the same functions its web page uses, so its normal capstone run log (`capstone/runs/log.jsonl`) also records these runs.
