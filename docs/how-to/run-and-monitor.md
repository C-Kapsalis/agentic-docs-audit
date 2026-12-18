# Run and monitor an audit

Once one session has worked (see {doc}`write-a-run-prompt`), let the supervisor run sessions until the audit reaches its stopping point. A full audit of a docs set of around 50 pages takes many sessions, across hours or days.

## Start the run

From the audit's folder, keep the machine awake for as long as the supervisor runs.

On macOS:

```bash
cd audits/<name>
caffeinate -dimsu python3 ../../kit/supervise.py
```

On Linux with systemd:

```bash
cd audits/<name>
systemd-inhibit python3 ../../kit/supervise.py
```

Keep a laptop on power with the lid open. The supervisor runs in the foreground, so leave the terminal open, or start it inside `tmux` or `screen` if you want to close the window.

If the agent needs to read GitHub issues and pull requests, sign in with `gh auth login` first or export a read-only token as `GH_TOKEN` in the same terminal. Some organizations refuse tokens that last too long: give the token a short expiry.

## Watch it

Three files tell you where the run is:

- `logs/supervisor.log`: one line when each session starts and ends, with the model, the minutes, and whether progress was saved. Model switches, rate limits and waits are logged here too.
- `PROGRESS.md`: the agent's own log, one line per unit of work, and the next three items.
- `logs/session-<n>.log`: everything one session printed, for when something looks wrong.

To follow the supervisor from another terminal:

```bash
tail -f audits/<name>/logs/supervisor.log
```

To see the audit's numbers at any point:

```bash
python3 skills/docs-audit-to-roadmap/scripts/audit.py count --file audits/<name>/<name>/audit.json
```

On macOS and on Linux desktops with `notify-send`, you also get a notification when the run completes, is blocked, waits for the daily limit, or reaches its session limit.

## Stop and resume

Press {kbd}`Ctrl+C`. The session in progress is cut off; work it already recorded stays on disk.

To resume, run the same command again. The next session reads `PROGRESS.md` and picks up from the last saved unit. A sandbox run that was cut off mid-way is in `PROGRESS.md` under "Sandbox run in progress", and the agent resumes or restarts it.

## Limit the run

`MAX_SESSIONS` caps the number of sessions, 400 by default:

```bash
MAX_SESSIONS=50 caffeinate -dimsu python3 ../../kit/supervise.py
```

## When it stops on its own

The supervisor stops when:

- the agent prints `RUN-COMPLETE` and `RUN-REPORT.md` exists: read {doc}`read-the-results`
- the agent prints `BLOCKED:` with a reason: nothing more can happen without a person. Read the reason in `logs/supervisor.log`, act on it, and start the supervisor again.
- it reaches `MAX_SESSIONS`

## Related

- {doc}`../reference/supervisor`
- {doc}`troubleshoot`
