# External MITRE Guidance

The tool's prompts use guidance from two MITRE Innovation Toolkit sources. The guidance text is not redistributed in this repository, and this project is not affiliated with or endorsed by MITRE. This page says where the sources are and exactly how to build the two local guidance files from them, so the tool you run uses the same guidance as the finished Problem Framer.

## Why the guidance is outside the repository

The two guidance files hold text copied word for word from MITRE materials. Those materials belong to The MITRE Corporation and are governed by their own terms, separately from this repository's license. This repository grants no rights to MITRE content. Citing a source here does not give permission to use it. You are responsible for checking and following the current terms of each source before you use it. Nothing on this page is legal advice.

## Sources

**1. Problem Framing (web page)**

- Source: MITRE Innovation Toolkit (ITK), Problem Framing
- Publisher: The MITRE Corporation
- Source URL: https://itk.mitre.org/toolkit-tools/problem-framing/
- Terms/License: the page links to no separate terms. Its footer states: "Material on this site is offered under a Creative Commons Attribution - Noncommercial-Share Alike license." No license version is given.
- Copyright/Attribution, from the page footer as saved on 2026-11-23: "Approved for Public Release; Distribution Unlimited Case #18-1663-5. Copyright © 2026 Innovation Toolkit - The MITRE Corporation. All Rights Reserved."

**2. Problem Framing Canvas V3 (PDF)**

- Source: Problem Framing Canvas V3, MITRE Innovation Toolkit
- Publisher: The MITRE Corporation
- Source URL: https://itk.mitre.org/wp-content/uploads/2021/01/Problem-Framing-Canvas-Color-Print.pdf
- Terms/License: the PDF gives no license or terms link.
- Copyright/Attribution, as printed on the PDF: "© 2020 The MITRE Corporation. All rights reserved. Approved for public release. Distribution unlimited PR_20-01469-4."
- Layout used by the instructions below: two pages. Page 1 is the canvas ("PROBLEM FRAMING CANVAS: Defining the Right Problem"). Page 2 is "TOOL TIPS: Problem Framing Canvas", which holds a numbered list of problem statements to avoid and a numbered QUESTION BANK.

The finished tool's guidance was built from copies of both sources saved on 2026-11-23.

## Getting the sources

Open both URLs in a web browser and save a copy of the page and the PDF for your own reference. Use normal browser access. The site may refuse automated downloads; do not try to get around that.

## Runtime files

The tool reads two plain text files from a folder named `MITRE-guidance` in the folder that contains this repository (the same folder that holds the API key file), not inside the repository:

```
<parent folder>/
├── APIKey.txt                     (or API-Key.txt)
├── MITRE-guidance/
│   ├── framer-guidance.txt        used by the Framer
│   └── reviewer-criteria.txt      used by the Independent Review
└── UMW-GBUS-562/                  this repository
```

Two templates in this folder show the exact layout of each file, with a comment for every place where source text goes:

| Template in this repository | Copy it to |
|---|---|
| [framer-guidance.example.txt](framer-guidance.example.txt) | `MITRE-guidance/framer-guidance.txt` |
| [reviewer-criteria.example.txt](reviewer-criteria.example.txt) | `MITRE-guidance/reviewer-criteria.txt` |

The templates contain no MITRE text. Copy each one to its runtime name, then fill it in from the top down using the rules below. The templates have different names from the runtime files and sit inside the repository, so the tool never reads them.

## How the tool reads the files

Knowing this lets you keep the template's comments in your finished files:

- Each file is read as UTF-8. Save it as UTF-8 without a byte-order mark: with one, the first line is not seen as a comment.
- A line whose very first character is `#` is a comment and is removed. A `#` later in a line, or after leading spaces, is not a comment.
- Everything else is kept as written, including section labels, blank lines between sections, and the order of lines. Only blank lines at the very start and end are removed.
- The remaining text is inserted unchanged into the prompt: `framer-guidance.txt` into the Framer prompt (`prompts/framer.txt`), and `reviewer-criteria.txt` into the Independent Review prompt (`prompts/reviewer.txt`).
- If `framer-guidance.txt` is missing or has nothing but comments and blank lines, each turn stops with "A required file is missing." before any model call. If `reviewer-criteria.txt` is missing or empty, framing still works, but the report says the Independent Review could not be produced.
- The tool checks only that a file is present and not empty. It does not check the content. A template that was copied but not filled in still loads, so use the checks under "Checking your files".

## What goes in `framer-guidance.txt`

Three sections, in this order, each starting with a label line written exactly as shown. Put one blank line between sections. Fifteen items in all.

**Section 1. Label: `How to use (page, Step 3):`**

One item: the full text of **STEP 3** under "How to do it" on the **web page**, as one line, with no number or bullet. Use the web page, not the similar "HOW" paragraph on the PDF Tool Tips page, which is worded differently. Do not include Steps 1, 2 or 4.

**Section 2. Label: `Canvas questions:`**

Nine items from **page 1 of the PDF** (the canvas), in this order, each on its own line starting with `- `. The canvas has two rows of boxes labelled Look Inward and Look Outward, then a Reframe row. Count boxes from left to right. Each item is either a box's bold title or one named italic prompt inside the box:

| # | Row, box | Box topic | Take |
|---|---|---|---|
| 1 | Look Inward, box 1 | the problem | the bold title |
| 2 | Look Inward, box 1 | the problem | the italic prompt at the foot of the box, about symptoms |
| 3 | Look Inward, box 2 | why it is not yet solved | the bold title only |
| 4 | Look Inward, box 3, lower half | assumptions and biases | the bold title only, ending at its question mark |
| 5 | Look Inward, box 4 | who experiences it | the bold title |
| 6 | Look Inward, box 4 | who experiences it | the first italic prompt, about when and where |
| 7 | Look Inward, box 4 | who experiences it | the second italic prompt, about consequences |
| 8 | Look Outward, box 1 | others who have it | the bold title only, ending at its question mark |
| 9 | Look Outward, box 2 | those who do not have it | the bold title only, ending at its question mark |

Do not include anything else from the canvas:

- not the italic hints or examples: the hint under the title of Look Inward box 1, the italic words after the bold title in Look Inward box 3, and the italic examples after the bold titles in Look Outward boxes 1 and 2;
- not the checkbox lists in Look Inward box 2 and Look Outward box 2, their "other" lines, or the italic line inviting more explanation. These are lists of possible reasons. The Framer must not suggest possible causes to the user, so adding them would change how it behaves;
- not the other italic prompts: the follow-up in Look Inward box 3 (on redesigning or reframing), the third prompt in Look Inward box 4 (on how experiences vary), and the follow-up in Look Outward box 1 (on how others deal with it);
- not the second bold heading in Look Outward box 2, which sits above its checkboxes;
- not these boxes at all: the upper half of Look Inward box 3 (our own part in the problem), Look Outward box 3 (who has been left out), Look Outward box 4 (who benefits, in two parts), and the whole Reframe row;
- not the row labels, the canvas heading, or the footer.

**Section 3. Label: `Question Bank:`**

Five items: QUESTION BANK items **1, 3, 5, 7 and 9**, using the numbers printed on the **PDF Tool Tips page (page 2)**. Put them in that order, each on its own line starting with `- `, without the number. Some items are two questions; copy the whole item. The three bullets indented under item 4 are not numbered items: do not count or include them.

The web page shows the same Question Bank as one unnumbered list with those three bullets moved up to the same level. Do not count the web page's bullets: counting them gives different questions.

## What goes in `reviewer-criteria.txt`

No section label. Eleven lines, from the **PDF Tool Tips page (page 2)**:

1. The sentence that introduces the numbered list of problem statements to avoid, as one line.
2. The ten numbered items that follow it, in order, each on its own line written as the number, a period, a space and the item (`1. ` … `10. `).

Do not include the Question Bank, the HOW or FACILITATION TIPS text, or anything else. The web page shows the same sentence and ten items as an unnumbered list; use the PDF's numbering.

## Copying text

- Copy wording, capitalisation and punctuation exactly as printed, including spacing inside an item such as a space after a slash.
- When the PDF wraps an item over several lines, join it into one line with single spaces.
- Curly or straight quotation marks and apostrophes, and "…" or "...", are all fine: they do not change how the tool behaves.
- Do not add your own words, numbering or explanations to non-comment lines. Lines starting with `#` are free for your own notes.

## Checking your files

Your files match the finished tool's guidance when:

- both files are in `MITRE-guidance/` beside the repository, with the exact names above;
- `framer-guidance.txt` has the three labels in order, with 1, 9 and 5 items under them, as selected above;
- `reviewer-criteria.txt` has the lead-in sentence and items 1 to 10;
- nothing from the "Do not include" lists has been added and no item is missing.

This command, run from the repository root, shows what the tool will see after it removes comments, and counts the items. It reads only your two files and calls no model:

```bash
.venv/bin/python - <<'EOF'
from pathlib import Path
folder = Path.cwd().parent / "MITRE-guidance"
for name in ("framer-guidance.txt", "reviewer-criteria.txt"):
    path = folder / name
    if not path.is_file():
        print(f"MISSING: {path}"); continue
    lines = path.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if not line.startswith("#")]
    items = [line.strip() for line in kept if line.strip()]
    print(f"== {name}: {len(items)} non-blank lines (expected {18 if name.startswith('framer') else 11})")
    print("\n".join(items))
EOF
```

Expect 18 lines for `framer-guidance.txt` (three labels and 15 items) and 11 for `reviewer-criteria.txt` (the lead-in sentence and ten items). Then read the printed lines against the rules above.

## If the sources have changed

These instructions describe the sources as saved on 2026-11-23: the web page with footer case number 18-1663-5, and the two-page PDF "Problem Framing Canvas V3" marked PR_20-01469-4. MITRE may revise either one.

- If the parts named above are still there and still worded the same, follow the instructions as written.
- If the web page and the PDF word the same item differently, use the source this page names for that section: the web page for Section 1, the PDF for everything else.
- If a named box, step or numbered item is missing, renumbered, or reworded, you are adapting the tool to a newer MITRE version, not rebuilding the finished one. Keep the same kind of selection (no answer lists, hints or possible causes), note the source date in a `#` comment at the top of each file, and do not assume the tool will behave as it did with the original guidance.

## Using different guidance

The two files in `MITRE-guidance/` are configuration. The tool inserts whatever they contain into its prompts, and nothing in the code calls or depends on MITRE. The instructions above rebuild the exact configuration the capstone was tested and evaluated with.

You may supply other guidance instead: your own, your organization's, or another method's, as long as you have the right to use it. Keep the file names and the format described under "How the tool reads the files", and keep an organization the prompts can still make sense of:

- `framer-guidance.txt` is background the Framer draws on when choosing its next question. The Framer prompt introduces it as material from an established problem-framing method, uses only what fits the user's thread, and follows its own rules where the two conflict. In the tested configuration it has labelled sections for a process instruction, core framing questions and supplementary questions.
- `reviewer-criteria.txt` is the quality guidance the Independent Review checks the problem statement against. Different criteria change what the Review points out.

The tool checks only that each file is present and not empty. It does not check whether other guidance is complete, coherent or suitable. Alternative guidance was not tested or evaluated as part of this capstone. It may change how the Framer and the Independent Review behave, and the capstone's results should not be assumed to carry over to it. You remain responsible for the rights to any guidance you use.
