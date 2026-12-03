# Capstone Write-up: Problem Framer

## What I Built
Problem Framer is a conversational tool that helps one person turn a concern, idea, or proposed solution into a clear problem frame before anyone starts solving. Each turn, the Framer reflects back what the person said and asks one targeted question. It keeps a favored solution separate from the underlying problem and records uncertainty as the person stated it. When the person chooses to see where things stand, the Framer integrates the whole conversation once into a structured frame: what the person supplied, the tool's interpretation, the assumptions and unknowns, and a concise problem statement. The person then confirms it, saves it as a draft, or keeps going. After that choice, a separate Independent Review assesses the frozen frame against MITRE problem-framing criteria. The tool writes two files: a Human Problem-Framing Report and an AI handoff that another AI can pick up.

The first version (Week 6) re-framed the conversation and ran a reviewer on every turn. Testing showed this was noisy and let the frame drift from turn to turn. Successive versions:
- moved to lean turns with one question each;
- built the frame only once, at the end, and froze it with a fingerprint;
- put the confirm or draft decision in the person's hands;
- moved the review to after that decision, so it can never change the frame;
- added local recovery of an unfinished conversation and a local web interface over the same product;
- added a code check that rejects a review containing placeholder text.

## Why This Approach
Techniques: Prompt engineering and Team.

- **Prompt engineering.** The job depends on disciplined elicitation, which is mostly instruction: stay solution-neutral, ask one thing at a time, keep the person's own hedges, and never make a summary stronger than its source. Three designed system prompts carry those rules (`prompts/framer.txt`, `prompts/framer-end.txt` and `prompts/reviewer.txt`), with MITRE guidance inserted. Strict JSON schemas shape every output, and code checks validate each one.
- **Team.** Framing and judging the framing are different jobs. Two specialists, the Framer and the Independent Review, have separate system prompts and separate calls, and a fixed code pipeline runs them in order. The review receives only a text copy of the frozen frame and runs after the person's decision, so it can point out weaknesses without rewriting what the person confirmed. Claude does not choose tools or their order, so this is not an Agent. No vector database is used, so it is not RAG.

Human oversight: Approval required. The tool writes nothing until the person has inspected the full frame and chosen to confirm it, save it as a draft, or keep framing. A frame is marked confirmed only when the person explicitly says it accurately represents their understanding. The tool never acts outside the conversation, because a problem frame is only useful if its owner agrees it says what they mean.

## Business Case
The primary user is a consultant who uses the tool with clients at the start of each engagement. An internal improvement lead at a company could use it the same way.

Who uses it: An independent management consultant, who runs the tool with each new client at the start of an engagement, about eight framing exercises a month.
Problem: Early problem elicitation and organization take hours of scarce senior consultant time per engagement, and rushed framing lets assumptions and premature solutions into projects, causing later rework.
Model: claude-opus-5-5
Prices used: $4.00 per million input tokens and $20.00 per million output tokens (Anthropic standard pricing, checked 2026-12-02).
Cost per run: $0.0590
Monthly volume: 40
Monthly cost: $2.36

**How the figures were worked out:**
- **Cost per run** is the average over all 150 `claude-opus-5-5` lines in `runs/log.jsonl`. Each line counts as one run, and its cost is (input_tokens × $4.00 + output_tokens × $20.00) / 1,000,000. The lines average 6,704.6 input tokens and 1,609.6 output tokens, which gives $0.059011 a run.
- **Monthly volume** is illustrative, not measured. It assumes about eight framing exercises a month at roughly five requests each. Longer sessions use more requests.
- **Monthly cost** is $0.0590 × 40 = $2.36.

## Example Run
This is one real request from the tool's run log, pasted unedited: the first turn of a session on the final model. The scenario, a small print shop considering a new printer, is made up.

```json
{"timestamp": "2026-11-30T20:33:17.038-05:00", "model": "claude-opus-5-5", "input": "User: I co-own a small sign and print shop: banners, yard signs, window graphics, that kind of thing. There are five of us. I run production and the business side; my business partner handles sales and design.\n\nWe've been redoing too many jobs. Something comes off the printer and it's wrong, or the customer rejects it, and we have to print it again. I'd guess it's three or four jobs a week out of maybe twenty-five or thirty. It eats material and ink, and last month we missed two install dates because of it, one of them for a store's grand opening.\n\nI'm pretty sure a lot of it is our printer. It's nine years old and the colors aren't consistent anymore. A vendor showed us a new model at a trade show and I'm seriously thinking about buying it. It's about $28,000, or we could lease it. It's faster, and it prints wider, so we could finally take on bigger jobs like wall wraps. The trade-show price is only good until the end of the month.\n\nI want to think this through before I spend that kind of money.", "output": "{\"reflection\": \"Your shop is redoing roughly three or four of every twenty-five or thirty jobs a week, which costs material and ink and contributed to two missed install dates last month. You suspect the aging printer is behind a lot of it, but that isn't established yet, so I'm treating it as your view. The new printer you're weighing would also bring speed and wider printing, which go beyond the redo problem.\", \"stated\": [\"The user co-owns a small sign and print shop (banners, yard signs, window graphics) with five people.\", \"The user runs production and the business side; their business partner handles sales and design.\", \"The shop is redoing too many jobs: something comes off the printer wrong, or the customer rejects it, and it has to be reprinted.\", \"The user's guess is three or four redone jobs a week out of maybe twenty-five or thirty.\", \"Redos use up material and ink.\", \"Last month the shop missed two install dates because of redos, one of them a store's grand opening.\", \"The current printer is nine years old, and the user says its colors aren't consistent anymore.\", \"A vendor showed them a new model at a trade show, about $28,000 to buy, with a lease option.\", \"The new model is faster and prints wider, which would let the shop take on bigger jobs like wall wraps.\", \"The trade-show price is only good until the end of the month.\", \"The user wants to think this through before spending that kind of money.\"], \"assumptions\": [\"The user believes the printer is behind a lot of the redos. This is their view and hasn't been established as the cause.\", \"I'm assuming, though the user hasn't said, that redos come from more than one kind of issue, since they described both prints coming out wrong and customers rejecting them.\"], \"unknowns\": [\"What is actually wrong in the redone jobs, and how many of them involve color inconsistency versus other issues.\", \"Why customers reject the jobs they reject.\", \"How much the redos cost in material, ink, and time.\", \"How much of the new printer's appeal is about fixing redos versus taking on bigger work or working faster.\", \"Whether the business partner sees the redo problem the same way.\"], \"quantities\": [{\"value\": \"roughly 10% to 16% of weekly jobs redone\", \"basis\": \"derived\", \"from\": [\"three or four redone jobs a week\", \"twenty-five or thirty jobs a week\"], \"note\": \"Low end is 3 of 30 (10%), high end is 4 of 25 (16%). It rests on the user's own guess, so it is approximate.\"}], \"proposed_solution\": \"Buy or lease a new, faster, wider-format printer (about $28,000 at a trade-show price that ends this month).\", \"status\": \"ready\", \"draft_statement\": \"A five-person sign and print shop is redoing about three or four of its twenty-five to thirty weekly jobs because prints come out wrong or customers reject them. The redos consume material and ink, and last month they led to two missed install dates, including one for a store's grand opening. Why the redos happen is not yet established.\", \"next_question\": \"If the new printer fixed nothing about the redos, would you still be seriously considering it for the speed and wider jobs, or is fixing the redos the main reason it's on the table?\", \"review\": [], \"reviewer_ran\": false, \"confirmed\": false}", "input_tokens": 4327, "output_tokens": 1407, "seconds": 15.04}
```

## Reflection
Failed run: 2026-11-26T10:07:01.961-05:00
What went wrong: When building the end-of-session frame, the Framer treated every field as a complete summary of its own. The statement retold the whole conversation and presented the board's caution as something that had already stood in the way of getting help, though the user had not yet raised the idea with the board. Some relationships described how a fact came up in the conversation instead of how it relates to other facts. The cause was the end-of-session prompt, which gave each field no distinct job and no rule against strengthening what the user said.
How I fixed it: I revised the end-of-session prompt (`prompts/framer-end.txt`) to give each field a complementary job: say each fact once, never make a summary stronger than its source, describe relationships between facts rather than the path through the conversation, and keep the problem statement to its core. Then I ran the identical conversation again.
Fixed run: 2026-11-26T10:44:52.701-05:00

Showcase permission: Yes
