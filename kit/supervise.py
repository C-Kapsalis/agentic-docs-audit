#!/usr/bin/env python3
"""Keep a docs audit running for hours: one short OpenCode session after another.

Each session reads RUN-PROMPT.md, resumes from PROGRESS.md, does a fixed amount of work,
saves, and ends with a status line. This script starts the next session, switches to the
next free model when one keeps failing, waits out rate limits, and stops when the agent
prints RUN-COMPLETE or BLOCKED.

Run it from the audit's folder (audits/<name>/), so the machine doesn't sleep:

    caffeinate -dimsu python3 ../../kit/supervise.py      # macOS
    systemd-inhibit python3 ../../kit/supervise.py        # Linux

Environment variables:
    MAX_SESSIONS    hard stop after this many sessions (default 400)
    PRIMARY_MODEL   the first OpenRouter model to try (default below)
    OPENROUTER_API_KEY  optional; only used to read the model catalog

Standard library only. Logs go to logs/ in the audit's folder.
"""
import datetime as dt
import hashlib
import json
import os
import pathlib
import platform
import re
import subprocess
import sys
import time
import urllib.request

# --- settings you may change -------------------------------------------------------------

PRIMARY = os.environ.get("PRIMARY_MODEL", "meta/muse-ember-1.1:free")
MAX_SESSIONS = int(os.environ.get("MAX_SESSIONS", 400))   # hard stop, whatever happens
SESSION_TIMEOUT_MIN = 90            # a session longer than this is treated as stuck
FAILS_BEFORE_SWITCH = 3             # failed sessions in a row before trying the next model
MIN_CONTEXT = 131072                # fallback models must offer at least this window
MAX_FALLBACKS = 6

# Check with `opencode run --help` before a long run. {model} and {message} are filled in.
OPENCODE_RUN = ["opencode", "run", "--model", "{model}", "{message}"]

MESSAGE = (
    "Read ./RUN-PROMPT.md in full and follow its section 2 for exactly one session: "
    "resume from PROGRESS.md, do at most 12 units of work, save, and end your reply with "
    "the status line that section 2 requires."
)

# -----------------------------------------------------------------------------------------

ROOT = pathlib.Path.cwd()
LOGS = ROOT / "logs"
MODELS_FILE = ROOT / "models.txt"
PROGRESS = ROOT / "PROGRESS.md"
PROMPT = ROOT / "RUN-PROMPT.md"


def log(msg):
    line = f"{dt.datetime.now().isoformat(timespec='seconds')}  {msg}"
    print(line, flush=True)
    with open(LOGS / "supervisor.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def notify(title, text):
    """A desktop notification on macOS or Linux; silently skipped when unavailable."""
    try:
        if platform.system() == "Darwin":
            subprocess.run(["osascript", "-e", f'display notification "{text}" with title "{title}"'],
                           timeout=10, check=False)
        else:
            subprocess.run(["notify-send", title, text], timeout=10, check=False)
    except Exception:
        pass


def check_prompt():
    """Refuse to start while the run prompt still has blanks to fill in."""
    if not PROMPT.exists():
        sys.exit("Run this from the audit's folder: RUN-PROMPT.md is not here.")
    text = PROMPT.read_text(encoding="utf-8")
    blocks = len(re.findall(r"<!-- FILL IN", text))
    placeholders = sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", text)))
    if blocks or placeholders:
        sys.exit("RUN-PROMPT.md isn't ready: "
                 + (f"{blocks} FILL IN comment(s) left. " if blocks else "")
                 + (f"Placeholders left: {', '.join(placeholders)}. " if placeholders else "")
                 + "Fill them in, delete the FILL IN comments, then start again.")


def is_free(model):
    """True for an OpenRouter ID ending in :free, or an OpenCode model ending in -free."""
    return model.endswith(":free") or (model.startswith("opencode/") and model.endswith("-free"))


def opencode_id(model):
    """The name OpenCode expects: its own models as they are, the rest through OpenRouter."""
    return model if model.startswith("opencode/") else "openrouter/" + model


def free_models():
    """Primary first, then free models that support tools, largest context first.

    models.txt, if present, wins: one model ID per line, in order. Edit it to choose your
    own fallbacks. A line is an OpenRouter ID ending in :free, or one of OpenCode's own
    free models, written as opencode/<name>-free. Nothing else is accepted, so nothing
    is billed.
    """
    if MODELS_FILE.exists():
        ids = [l.strip() for l in MODELS_FILE.read_text().splitlines()
               if l.strip() and not l.startswith("#")]
        bad = [m for m in ids if not is_free(m)]
        if bad:
            sys.exit(f"models.txt lists non-free models, which would be billed: {bad}")
        return ids

    headers = {"User-Agent": "agentic-docs-audit-supervisor"}
    if os.environ.get("OPENROUTER_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["OPENROUTER_API_KEY"]
    req = urllib.request.Request("https://openrouter.ai/api/v1/models", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)["data"]
    except Exception as e:
        log(f"Couldn't read the OpenRouter catalog ({e}). Using {PRIMARY} only; "
            "write models.txt yourself to add fallbacks.")
        return [PRIMARY]
    candidates = [
        m for m in data
        if m["id"].endswith(":free")
        and m["id"] != PRIMARY
        and "tools" in (m.get("supported_parameters") or [])
        and (m.get("context_length") or 0) >= MIN_CONTEXT
    ]
    candidates.sort(key=lambda m: m.get("context_length") or 0, reverse=True)
    ids = [PRIMARY] + [m["id"] for m in candidates[:MAX_FALLBACKS]]
    MODELS_FILE.write_text(
        "# Free models tried in this order. Edit freely; only :free IDs are allowed.\n"
        "# Written by supervise.py on " + dt.date.today().isoformat() + " from the OpenRouter catalog.\n"
        + "\n".join(ids) + "\n")
    return ids


def progress_hash():
    if not PROGRESS.exists():
        return None
    return hashlib.sha256(PROGRESS.read_bytes()).hexdigest()


def seconds_to_utc_midnight():
    now = dt.datetime.now(dt.timezone.utc)
    tomorrow = (now + dt.timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)
    return int((tomorrow - now).total_seconds())


def run_session(model, n):
    cmd = [part.format(model=opencode_id(model), message=MESSAGE) for part in OPENCODE_RUN]
    out_path = LOGS / f"session-{n:04d}.log"
    log(f"session {n} starts on {model}")
    start = time.time()
    with open(out_path, "w", encoding="utf-8") as out:
        proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, cwd=ROOT)
        try:
            proc.wait(timeout=SESSION_TIMEOUT_MIN * 60)
            timed_out = False
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            timed_out = True
    minutes = (time.time() - start) / 60
    text = out_path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", text)   # strip terminal color codes
    tail = text[-4000:]
    # The status line must be one of the last lines on its own, so a quote of the prompt
    # earlier in the session can't trigger it.
    last = "\n".join([l.strip() for l in text.splitlines() if l.strip()][-8:])
    complete = bool(re.search(r"^RUN-COMPLETE$", last, re.M)) and (ROOT / "RUN-REPORT.md").exists()
    return {
        "exit": proc.returncode,
        "timed_out": timed_out,
        "minutes": minutes,
        "tail": tail,
        "complete": complete,
        "blocked": re.search(r"^BLOCKED:.*$", last, re.M),
        "done": bool(re.search(r"^SESSION-DONE\b", last, re.M)),
        "daily_cap": re.search(r"per[- ]day|daily (limit|cap)|free-models-per-day", tail, re.I),
        "rate_limited": re.search(r"\b429\b|rate[- ]limit", tail, re.I),
    }


def main():
    check_prompt()
    LOGS.mkdir(exist_ok=True)

    models = free_models()
    log("models, in order: " + ", ".join(models))
    idx, fails, backoff = 0, 0, 60

    for n in range(1, MAX_SESSIONS + 1):
        model = models[idx]
        before = progress_hash()
        r = run_session(model, n)
        moved = progress_hash() != before
        log(f"session {n} ended after {r['minutes']:.1f} min, exit {r['exit']}, "
            f"progress {'saved' if moved else 'unchanged'}"
            + (", timed out" if r["timed_out"] else ""))

        if r["complete"]:
            log("RUN-COMPLETE. Stopping.")
            notify("Docs audit", "Run complete. Read RUN-REPORT.md.")
            return
        if r["blocked"]:
            log(f"Agent is blocked: {r['blocked'].group(0)}")
            notify("Docs audit", "Blocked: see logs/supervisor.log")
            return

        if r["done"] and moved:
            fails, backoff = 0, 60
            continue

        # Something went wrong.
        if r["daily_cap"]:
            wait = seconds_to_utc_midnight()
            log(f"Daily free-model cap reached. Sleeping {wait // 60} min until after midnight UTC.")
            notify("Docs audit", "Daily free-model cap reached; resuming after midnight UTC.")
            time.sleep(wait)
            continue

        fails += 1
        if r["rate_limited"]:
            log(f"Rate limited. Waiting {backoff} s.")
            time.sleep(backoff)
            backoff = min(backoff * 2, 900)

        if fails >= FAILS_BEFORE_SWITCH:
            idx = (idx + 1) % len(models)
            fails = 0
            log(f"Switching to {models[idx]} after {FAILS_BEFORE_SWITCH} failed sessions.")
            if idx == 0:
                log("Tried every model. Waiting 30 min before starting the list again.")
                time.sleep(1800)
        else:
            time.sleep(30)

    log(f"Reached MAX_SESSIONS ({MAX_SESSIONS}). Stopping.")
    notify("Docs audit", "Supervisor stopped at its session limit.")


if __name__ == "__main__":
    main()
