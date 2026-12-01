# Model prices and compatibility: sources

Checked 2026-11-30 (US Eastern evening; documentation fetched 2026-12-01 UTC), before any comparison call.

## Prices used in prices.csv

Standard prices: not batch, and not prompt caching (the capstone sends no `cache_control`, so caching is off).

| Model (as the code sends it) | Input, $ per million tokens | Output, $ per million tokens | Source row |
|---|---|---|---|
| `claude-opus-5-5` | 4.00 | 20.00 | "Claude Opus 5.5: $4 / MTok base input, $20 / MTok output" |
| `claude-haiku-5-5` | 0.10 | 0.50 | "Claude Haiku 5.5 (for prompts up to 100,000 tokens): $0.10 / MTok base input, $0.50 / MTok output" |

Source: Anthropic, Pricing, https://platform.claude.com/docs/en/about-claude/pricing (model pricing table). Haiku 5.5 has a higher rate for prompts over 100,000 tokens ($0.50 / $2.50); every capstone request is far below that (the largest request so far is under 10,000 input tokens), so the lower rate applies.

The judge model, `claude-fable-5-2` ($8 / $40 per million tokens on the same page), is evaluation overhead and is not in prices.csv or in any candidate figure.

## Model identity and compatibility

- Model IDs `claude-opus-5-5` and `claude-haiku-5-5` (and the judge, `claude-fable-5-2`): Anthropic, Models overview, https://platform.claude.com/docs/en/about-claude/models/overview ("Claude API ID" row). Default effort there: Opus 5.5 `medium`, Haiku 5.5 `medium`, Fable 5.2 `high`.
- Structured outputs (`output_config.format` with a JSON schema, which the capstone uses for every call): Anthropic, Structured outputs, https://platform.claude.com/docs/en/build-with-claude/structured-outputs ("supportedModels" lists `claude-opus-5-5`, `claude-haiku-5-5` and `claude-fable-5-2`).
- Confirmed again through the Models API (`models.retrieve`, a metadata request, not a model call) on 2026-11-30: all three models exist, `structured_outputs.supported` is true, and `effort` supports low, medium, high, xhigh and max.
