"""Local web interface for the problem-framing tool: a thin layer over the same product the CLI uses.

Usage (from the repository root):
    .venv/bin/python capstone/web.py
    Then open the address it prints. Add --model or --effort to change the model settings, exactly as
    with the CLI, --port to use another port, or --no-browser to skip opening a browser window.

The page talks only to this program, on this computer (127.0.0.1). The API key, the client, file paths
and the frozen framing state stay here; the browser receives only what the user is shown. Every
semantic step is the product's own: frame_turn for a turn, build_basis for "See where things stand",
session_end.freeze and finish for "Looks right" or "Save as a draft", and the recovery module for the
one unfinished conversation. This module orders those calls the way run_loop and end_session do in the
CLI and presents their results. It adds no state, prompt, model role or output of its own.
"""

import argparse
import fcntl
import hashlib
import html
import json
import re
import sys
import threading
import uuid
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import anthropic

import problem_framer as F
import recovery
import session_end

HERE = Path(__file__).resolve().parent
PAGE_FILE = HERE / "web_page.html"
HOST = "127.0.0.1"
PORT = 8765
EFFORTS = ["low", "medium", "high", "xhigh", "max"]  # the same choices as the CLI's --effort
MAX_BODY = 4 * 1024 * 1024  # generous room for pasted material; a guard, not a feature

OPENING = "Tell me about the concern, opportunity, idea, or proposed solution you are working through."
CONTINUE_TEXT = "Tell me what to correct or add."
QUESTION = "Does this draft reflect what you mean?"
NO_CONFIRM = "There is no problem statement you can confirm yet, so you can save a draft or continue."
DRAFT_MEANING = f"Save as a draft, not confirmed. {session_end.PAUSE_MEANING}"
CONTINUE_MEANING = "Correct something or keep going. Nothing is saved."
REVIEW_MISSING = "The Independent Review could not be produced for this session."
CONFLICT = ("The unfinished conversation was changed outside this page, for example by the command-line tool. "
            "Nothing was done. Reload this page to see the current conversation.")


class Refused(Exception):
    """The action is not available now. Nothing was changed."""


class Stale(Exception):
    """The page acted on an out-of-date view. Nothing was changed."""


def slot_digest() -> str | None:
    """A hash of the recovery file as it is on disk now, or None if there is none."""
    try:
        return hashlib.sha256(F.RECOVERY_FILE.read_bytes()).hexdigest()
    except FileNotFoundError:
        return None
    except OSError:
        return "unreadable"


class WebSession:
    """The one conversation this page works on. It mirrors the CLI's in-memory lists and nothing more.

    Authoritative content lives where it does for the CLI: the conversation in the recovery file, the
    frozen state and outputs in the session folder that finish writes. The basis held at the checkpoint
    is only ever passed, unchanged, to freeze.
    """

    def __init__(self, run: F.Run):
        self.run = run
        run.source = "interactive"  # the same diagnostic source as the CLI; the canonical log has no source
        self.version = 0
        self.phase = "starting"
        self.transcript: list[str] = []
        self.said: list[str] = []
        self.created = ""
        self.offer: dict | None = None
        self.checkpoint: dict | None = None
        self.done: dict | None = None
        self.notices: list[dict] = []
        self.slot: str | None = None  # the recovery file as this page last saw or wrote it

    # --- the one entry point, used by the server and the tests --------------------------------

    def act(self, action: str, version: int | None = None, **params) -> None:
        """Run one user action. Raises Stale or Refused without changing anything."""
        handlers = {"open": self.open, "resume": self.resume, "new": self.start_new, "not_now": self.not_now,
                    "send": self.send, "end": self.end, "choose": self.choose, "leave": self.leave}
        if action not in handlers:
            raise Refused("Unknown action.")
        allowed = {"open": {"fresh"}, "new": {"confirmed"}, "send": {"message"}, "choose": {"choice"}}.get(action, set())
        if not set(params) <= allowed:
            raise Refused("Bad request.")
        if action != "open" and version != self.version:
            raise Stale("This page was out of date, so nothing was done. It now shows the current state.")
        self.notices = []
        handlers[action](**params)
        self.version += 1

    def note(self, kind: str, text: str) -> None:
        self.notices.append({"kind": kind, "text": text})

    def need(self, *phases: str) -> None:
        if self.phase not in phases:
            raise Refused("That is not available right now.")

    def check_slot(self) -> None:
        if slot_digest() != self.slot:
            raise Refused(CONFLICT)

    # --- starting, resuming, leaving (the CLI's open_session, /quit and exit) -----------------

    def open(self, fresh: bool = False) -> None:
        """The CLI's startup check: a clean start, or the offer to resume the one unfinished conversation.

        A reload after a finished session keeps showing that session's saved outputs until the user asks
        for a new conversation (fresh). Nothing is resumed or discarded without the user choosing it.
        """
        if self.phase == "done" and not fresh:
            return
        if self.run.client is not None and not isinstance(self.run.client, anthropic.Anthropic) \
                and F.RECOVERY_FILE == F.PRODUCTION_RECOVERY:
            raise F.FramingError("recovery", "A stand-in client may not use the real recovery file.")
        self.transcript, self.said, self.offer, self.checkpoint, self.done = [], [], None, None, None
        try:
            state = recovery.load(F.RECOVERY_FILE)
        except recovery.RecoveryError as error:
            moved = recovery.set_aside(F.RECOVERY_FILE)
            self.note("warn", f"Unfinished work was found but could not be recovered ({error}) "
                              f"It was set aside as {moved.name}.")
            return self.clean()
        if state is None:
            return self.clean()
        done = recovery.completed(F.SESSIONS, state["session_id"])
        if done:
            recovery.discard(F.RECOVERY_FILE)
            self.note("info", f"Your last conversation was already saved in {done.relative_to(F.SESSIONS.parent)}. "
                              "Starting a new one.")
            return self.clean()
        self.offer, self.phase, self.slot = state, "offer", slot_digest()

    def clean(self) -> None:
        self.run.session_id = uuid.uuid4().hex[:12]
        self.transcript, self.said = [], []
        self.created = datetime.now().astimezone().isoformat(timespec="seconds")
        self.phase, self.slot = "framing", slot_digest()

    def resume(self) -> None:
        self.need("offer")
        self.check_slot()
        state, self.offer = self.offer, None
        self.run.session_id = state["session_id"]
        self.transcript, self.said, self.created = list(state["transcript"]), list(state["said"]), state["created"]
        self.phase = "framing"
        self.note("info", "Resuming your conversation.")
        if recovery.pending(state):
            self.note("info", "Your last message had not been answered yet, so here is the answer.")
            self.answer()

    def start_new(self, confirmed: bool = False) -> None:
        self.need("offer")
        if confirmed is not True:
            raise Refused("Starting new deletes the unfinished conversation. Confirm to delete it.")
        self.check_slot()
        recovery.discard(F.RECOVERY_FILE)
        self.offer = None
        self.clean()

    def not_now(self) -> None:
        """Leave the startup offer without touching the unfinished conversation (the CLI's exit)."""
        self.need("offer")
        self.offer, self.phase = None, "away"
        self.note("info", F.KEPT)

    def leave(self) -> None:
        """Leave for now: stop without a basis, review or outputs. The conversation stays recoverable."""
        self.need("framing")
        self.phase = "away"
        self.note("info", F.KEPT if self.said else "Nothing was kept, because nothing was said yet.")

    # --- framing turns (the CLI's run_loop) ----------------------------------------------------

    def send(self, message: str = "") -> None:
        """One user message, however long, as one message: the same transcript and said lists as the CLI."""
        self.need("framing")
        if not isinstance(message, str):
            raise Refused("The message must be text.")
        message = message.replace("\r\n", "\n").replace("\r", "\n").strip()
        if not message:
            raise Refused("Type or paste a message first.")
        self.check_slot()
        self.transcript.append(f"User: {message}")
        self.said.append(message)
        self.keep()  # before the call, so the message survives a failed or interrupted call
        self.answer()

    def keep(self) -> None:
        try:
            recovery.save(F.RECOVERY_FILE, self.run.session_id, self.created, self.run.model, self.run.effort,
                          self.transcript, self.said)
        except OSError as error:
            self.note("warn", f"Warning: the conversation could not be kept for recovery ({error.strerror}).")
        self.slot = slot_digest()

    def answer(self) -> None:
        try:
            result = F.frame_turn("\n\n".join(self.transcript), self.run, "\n".join(self.said))
        except F.FramingError as error:
            self.failed(error, "Your message is kept. You can send another message.")
            return
        self.transcript.append(f"Tool: {F.turn_text(result)}")
        self.keep()

    def failed(self, error: F.FramingError, after: str) -> None:
        """Show the product's error. A missing-file error is shown without its local path."""
        print(f"Error: {error}", file=sys.stderr)
        self.note("error", f"Error: {F.public_reason(error)} {after}")

    # --- the checkpoint (the CLI's /end and end_session) ---------------------------------------

    def end(self) -> None:
        """See where things stand: the same one build_basis call as /end. Nothing is saved yet."""
        self.need("framing")
        if not self.said:
            raise Refused("There is nothing to end yet.")
        try:
            basis, held = F.build_basis("\n\n".join(self.transcript), self.said, self.run)
        except F.FramingError as error:
            self.failed(error, "Nothing was saved. You can try See where things stand again or keep going.")
            return
        choices = ["confirm", "pause", "continue"] if session_end.can_confirm(basis, held) else ["pause", "continue"]
        self.checkpoint = {"basis": basis, "held": held, "view": session_end.understanding(basis, held),
                           "choices": choices}
        self.phase = "checkpoint"  # the view is shown, never added to the transcript (as in the CLI)

    def choose(self, choice: str = "") -> None:
        self.need("checkpoint")
        point = self.checkpoint
        if choice == "continue":
            self.checkpoint, self.phase = None, "framing"
            self.note("info", CONTINUE_TEXT)
            return
        if choice not in point["choices"]:
            raise Refused("That choice is not available here.")
        self.check_slot()
        record = session_end.freeze(point["basis"], point["held"], choice, datetime.now().astimezone())
        try:
            path = F.finish(self.run, record, self.said, point["view"])
        except OSError as error:
            self.note("error", f"Error: the session could not be saved ({error.strerror}). Nothing was saved as "
                               "finished, and your conversation is kept. You can choose again.")
            return
        except Exception as error:  # the CLI would stop here; the page says so and leaves everything in place
            print(f"Error: the session could not be finished: {type(error).__name__}: {error}", file=sys.stderr)
            self.note("error", f"Error: the session could not be finished ({type(error).__name__}). Nothing was "
                               "saved as finished, and your conversation is kept.")
            return
        report = (path / session_end.REPORT_FILE).read_text(encoding="utf-8")
        handoff = (path / session_end.HANDOFF_FILE).read_text(encoding="utf-8")
        try:
            recovery.discard(F.RECOVERY_FILE)  # only now: both outputs are written and the frame was re-checked
        except OSError:
            pass  # the next start sees this session's saved outputs and retires the file then
        self.slot = slot_digest()
        self.done = {"choice": choice, "saved_in": str(path.relative_to(F.SESSIONS.parent)),
                     "report": report, "handoff": handoff}
        self.checkpoint, self.phase = None, "done"
        if REVIEW_MISSING in report:
            self.note("warn", "The Independent Review could not be produced. The report says so, and the framing "
                              "is unaffected.")

    # --- what the browser receives --------------------------------------------------------------

    def view(self) -> dict:
        """Only what the user is shown. No client, key, path outside the tool's folder, or frozen state."""
        state = {"version": self.version, "phase": self.phase, "notices": self.notices, "opening": OPENING,
                 "conversation": [{"who": "you" if line.startswith("User: ") else "framer", "text": line[6:]}
                                  for line in self.transcript],
                 "can_end": bool(self.said)}
        if self.phase == "offer":
            said = self.offer["said"]
            state["offer"] = {"updated": self.offer["updated"], "count": len(said),
                              "begins": " ".join(said[0].split()[:12]), "pending": recovery.pending(self.offer)}
        if self.phase == "checkpoint":
            can = "confirm" in self.checkpoint["choices"]
            state["checkpoint"] = {
                "view": self.checkpoint["view"], "question": QUESTION, "can_confirm": can,
                "confirm_meaning": f"{session_end.CONFIRM_MEANING}\n{session_end.CONFIRM_LIMIT}" if can else "",
                "no_confirm": "" if can else NO_CONFIRM,
                "draft_meaning": DRAFT_MEANING, "continue_meaning": CONTINUE_MEANING}
        if self.phase == "done":
            state["done"] = {"status": F.CHOICE_LINES[self.done["choice"]], "saved_in": self.done["saved_in"],
                             "report_html": render_markdown(self.done["report"])}
        return state


# --- Markdown display ----------------------------------------------------------------------------
# The report is displayed from the saved file. Only the forms the renderer in outputs.py writes are
# styled (headings, bullets, paragraphs, bold, italics); anything else is shown as escaped text, so no
# content can be lost or run as markup. The downloaded file is the saved file itself.

def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?![\s*])(.+?)(?<![\s*])\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"(?<![\w_])_(?![\s_])(.+?)(?<![\s_])_(?![\w_])", r"<em>\1</em>", text)


def render_markdown(markdown: str) -> str:
    parts, bullets, lines = [], [], []

    def flush() -> None:
        if bullets:
            parts.append("<ul>" + "".join(f"<li>{inline(b)}</li>" for b in bullets) + "</ul>")
            bullets.clear()
        if lines:
            parts.append("<p>" + "<br>".join(inline(line) for line in lines) + "</p>")
            lines.clear()

    for line in markdown.splitlines():
        heading = re.match(r"(#{1,3}) (.+)", line)
        if heading:
            flush()
            level, text = len(heading[1]), heading[2]
            if level == 2 and text == "Independent Review":
                parts.append('<hr class="review-divider">')
            parts.append(f"<h{level}>{inline(text)}</h{level}>")
        elif line.startswith("- "):
            if lines:
                flush()
            bullets.append(line[2:])
        elif not line.strip():
            flush()
        else:
            if bullets:
                flush()
            lines.append(line)
    flush()
    return "\n".join(parts)


# --- The local server ------------------------------------------------------------------------------

DOWNLOADS = {"/download/report": ("report", session_end.REPORT_FILE),
             "/download/state": ("handoff", session_end.HANDOFF_FILE)}
SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                               "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
}


def make_server(session: WebSession, port: int = PORT) -> ThreadingHTTPServer:
    """A server on 127.0.0.1 only. One lock serializes every action, so a request never overlaps another."""
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:  # no request lines in the terminal
            pass

        def host_ok(self) -> bool:
            port_now = self.server.server_address[1]
            return self.headers.get("Host") in {f"127.0.0.1:{port_now}", f"localhost:{port_now}"}

        def send(self, status: int, body: bytes, content_type: str, extra: dict | None = None) -> None:
            self.send_response(status)
            for name, value in {**SECURITY_HEADERS, "Content-Type": content_type,
                                "Content-Length": str(len(body)), **(extra or {})}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def reply(self, status: int, error: str = "") -> None:
            body = json.dumps({"state": session.view(), "error": error}, ensure_ascii=False).encode("utf-8")
            self.send(status, body, "application/json; charset=utf-8")

        def do_GET(self) -> None:
            if not self.host_ok():
                return self.send(403, b"Forbidden", "text/plain; charset=utf-8")
            if self.path == "/":
                return self.send(200, PAGE_FILE.read_bytes(), "text/html; charset=utf-8")
            if self.path in DOWNLOADS:
                key, name = DOWNLOADS[self.path]
                with lock:
                    text = session.done[key] if session.phase == "done" and session.done else None
                if text is None:
                    return self.send(404, b"Nothing to download yet.", "text/plain; charset=utf-8")
                return self.send(200, text.encode("utf-8"), "text/markdown; charset=utf-8",
                                 {"Content-Disposition": f'attachment; filename="{name}"'})
            self.send(404, b"Not found", "text/plain; charset=utf-8")

        def do_POST(self) -> None:
            if not self.host_ok() or self.headers.get("X-Framer") != "1" \
                    or not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self.send(403, b"Forbidden", "text/plain; charset=utf-8")
            action = self.path.removeprefix("/api/")
            try:
                length = int(self.headers.get("Content-Length") or 0)
                if not 0 <= length <= MAX_BODY:
                    raise ValueError
                body = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError
            except (ValueError, json.JSONDecodeError):
                return self.send(400, b"Bad request", "text/plain; charset=utf-8")
            version = body.pop("version", None)
            with lock:
                try:
                    session.act(action, version, **body)
                except Stale as error:
                    return self.reply(409, str(error))
                except Refused as error:
                    return self.reply(400, str(error))
                except F.FramingError as error:
                    return self.reply(500, f"Error: {F.public_reason(error)}")
                except Exception as error:  # never a traceback or a path in the page
                    print(f"Unexpected error: {type(error).__name__}: {error}", file=sys.stderr)
                    return self.reply(500, f"Something went wrong ({type(error).__name__}). Reload the page; "
                                           "your conversation is kept as it was last saved.")
                self.reply(200)

    return ThreadingHTTPServer((HOST, port), Handler)


def take_lock():
    """Allow one web interface at a time on this computer's recovery slot. Returns the open lock file."""
    F.RECOVERY_FILE.parent.mkdir(parents=True, exist_ok=True)
    handle = (F.RECOVERY_FILE.parent / ".web.lock").open("w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Problem-framing tool, local web interface")
    parser.add_argument("--model", default=F.MODEL, help=f"model for both roles (default: {F.MODEL})")
    parser.add_argument("--effort", default=F.EFFORT, choices=EFFORTS, help=f"effort for both roles (default: {F.EFFORT})")
    parser.add_argument("--port", type=int, default=PORT, help=f"local port (default: {PORT})")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    lock = take_lock()
    if lock is None:
        print("The web interface is already running in another window. Use that one.", file=sys.stderr)
        return 1
    try:
        server = make_server(WebSession(F.Run(model=args.model, effort=args.effort)), args.port)
    except OSError as error:
        print(f"Could not start on port {args.port} ({error.strerror}). Try --port with another number.",
              file=sys.stderr)
        return 1
    url = f"http://{HOST}:{server.server_address[1]}/"
    print(f"The problem-framing tool is running at {url}\nOpen it in your browser. Press Ctrl+C here to stop.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. An unfinished conversation is kept, so you can resume it next time.")
    finally:
        server.server_close()
        lock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
