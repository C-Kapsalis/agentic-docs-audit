# Supervisor

`kit/supervise.py` starts one OpenCode session after another in an audit's folder until the agent finishes, gets blocked, or a session limit is reached. It uses the Python standard library only.

## Usage

Run it from the audit's folder:

```bash
python3 ../../kit/supervise.py
```

The current directory is the audit's folder: the supervisor reads `RUN-PROMPT.md` and `PROGRESS.md` there and writes `logs/` and `models.txt` there.

## Environment variables

| Variable | Default | Effect |
|---|---|---|
| `MAX_SESSIONS` | `400` | Stop after this many sessions, whatever happens |
| `PRIMARY_MODEL` | `meta/muse-ember-1.1:free` | The first model to try, when the supervisor writes `models.txt` |
| `OPENROUTER_API_KEY` | none | Optional. Sent when reading OpenRouter's model catalog. Sessions use the key OpenCode is configured with |

## Settings in the file

Change these at the top of `supervise.py`.

| Setting | Default | Meaning |
|---|---|---|
| `SESSION_TIMEOUT_MIN` | `90` | A session running longer than this many minutes is stopped and counted as failed |
| `FAILS_BEFORE_SWITCH` | `3` | Failed sessions in a row before moving to the next model |
| `MIN_CONTEXT` | `131072` | Smallest context window, in tokens, for a fallback model picked from the catalog |
| `MAX_FALLBACKS` | `6` | How many fallback models to pick from the catalog |
| `OPENCODE_RUN` | `opencode run --model openrouter/{model} {message}` | The command for one session. `{model}` and `{message}` are filled in |
| `MESSAGE` | Tells the agent to read `RUN-PROMPT.md` and follow its section 2 for one session | The message each session starts with |

## Before the first session

The supervisor stops before starting a session when:

- `RUN-PROMPT.md` isn't in the current directory
- `RUN-PROMPT.md` still has a `<!-- FILL IN` comment or a `{{UPPERCASE}}` placeholder
- `models.txt` lists a model ID that doesn't end in `:free`

## Model list

If `models.txt` exists in the audit folder, the supervisor uses it as is: one model ID per line, `#` for comments. Otherwise it reads `https://openrouter.ai/api/v1/models`, keeps free models that support tools and have at least `MIN_CONTEXT` tokens of context, sorts them by context window, largest first, and writes `models.txt` with `PRIMARY_MODEL` first and up to `MAX_FALLBACKS` after it. If the catalog can't be read, it uses `PRIMARY_MODEL` alone.

## Status lines

The agent ends every session with one of these lines. The supervisor looks for them in the last eight non-empty lines of the session's output, so a quote of the run prompt earlier in a session can't trigger them.

| Line | What the supervisor does |
|---|---|
| `SESSION-DONE: more work remains` | Starts the next session, if `PROGRESS.md` changed. If it didn't, the session counts as failed |
| `RUN-COMPLETE` | Stops, if `RUN-REPORT.md` exists. If it doesn't, the line is ignored |
| `BLOCKED: <reason>` | Stops and logs the reason |

## How a session is judged

A session succeeded if it printed `SESSION-DONE` and `PROGRESS.md` changed. Anything else is a failure, and the supervisor checks the last 4,000 characters of the session's output:

| Found in the output | Response |
|---|---|
| A daily-limit message (`per day`, `daily limit`, `daily cap`, `free-models-per-day`) | Sleeps until 00:05 UTC, then starts the next session. Doesn't count as a failure |
| `429` or `rate limit` | Waits, starting at 60 seconds and doubling each time up to 900. Counts as a failure |
| Anything else | Waits 30 seconds. Counts as a failure |

After `FAILS_BEFORE_SWITCH` failures in a row, it moves to the next model. After the last model, it waits 30 minutes and starts the list again. A success resets the failure count and the wait.

## Logs

| File | Contents |
|---|---|
| `logs/supervisor.log` | One timestamped line per event: the model list, each session's start and end with minutes, exit code and whether progress was saved, waits and switches |
| `logs/session-<nnnn>.log` | Everything one session printed, numbered from `0001` |

## Notifications

On macOS the supervisor shows a notification with `osascript`, and on Linux with `notify-send` if it's installed, when the run completes, is blocked, reaches the daily limit or reaches `MAX_SESSIONS`. If neither works, it carries on silently.
