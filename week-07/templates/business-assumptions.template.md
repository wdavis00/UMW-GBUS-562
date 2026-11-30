# Business-cost inputs (template, empty)

Pre-assignment preparation. Nothing here is chosen yet. Each value is filled in only after the Canvas
Week 7 assignment and real evaluation evidence show the category applies, and every value needs a source.
Leave a category out if it does not apply.

| Category | Used by | Value | Unit | Source | Date |
|---|---|---|---|---|---|
| Model prices (input and output, per model) | `templates/prices.template.json` | | | | |
| Failure frequency, per failure type | `business.failure_cost` (observed / sessions observed, from functional results) | | count / sessions | observations | |
| Direct consequence of one failure | `business.failure_cost(consequence_cost=...)` | | currency | | |
| Human handling or rework time per failure | `business.failure_cost(handling_hours=...)` | | hours | | |
| Labor rate for that handling | `business.failure_cost(labor_rate=...)` | | currency / hour | | |
| Human or expert alternative: type of labor | `business.human_alternative` | | | | |
| Human or expert alternative: rate | `business.human_alternative` | | currency / hour | | |
| Human or expert alternative: time for comparable work | `business.human_alternative` | | hours | | |
| Volume | `business.period_total` | | sessions / period | | |
