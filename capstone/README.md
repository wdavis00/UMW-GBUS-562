# Problem Framer

## What It Does
Problem Framer helps a person understand a problem before anyone starts solving it. People often bring a concern, an idea, or a solution they already favor. Then the work goes ahead on assumptions nobody checked. Problem Framer holds a short conversation instead. Each turn, it reflects back what you said and asks one useful question. It keeps your proposed solution separate from the problem underneath it, and it records your uncertainty as you stated it. When you are ready, it assembles one problem frame: what you said, how the tool reads it, its assumptions, the open unknowns, and a concise problem statement. You confirm it, save it as a draft, or keep going. A separate Independent Review then checks the frame against MITRE problem-framing criteria. The tool writes a report for people and a handoff another AI can continue from. It is meant for consultants, improvement leads, and anyone starting a project. It does not choose a solution, and it never decides for you.

## Demo
![How Problem Framer works: progressive framing, the user's confirm or pause decision, the frozen problem frame, the Independent Review, and the two outputs](framer-architecture.png)

**Demo video: not yet recorded. The link will be added here.** The demo will show a short session in the local web interface, from a first concern through the user's confirmation to the finished report and AI handoff.

Example outputs from a confirmed session with a made-up scenario are in [examples/confirmed-music-school](examples/confirmed-music-school/).

## How to Run
You need Python 3.13 and an Anthropic API key. Put the key in a file named `APIKey.txt` (or `API-Key.txt`) in the folder that contains this repository, never inside the repository. Also put the two MITRE guidance text files in a `MITRE-guidance` folder there; [mitre-sources.md](mitre-sources.md) says what they contain.

From the repository root:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r capstone/requirements.txt
.venv/bin/python capstone/web.py
```

The web interface opens in your browser at http://127.0.0.1:8765/. It runs only on your computer, and the key never reaches the page. Use `--port` to choose another port, or `--no-browser` to skip opening a window.

To use the terminal instead:

```bash
.venv/bin/python capstone/problem_framer.py
```

Type `/end` to see where things stand, then `confirm` or `draft`. Each request is logged to `capstone/runs/log.jsonl`. Finished sessions are saved in `capstone/sessions/`, which is not committed.
