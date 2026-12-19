# Troubleshoot a run

Most problems show up in `logs/supervisor.log`. Start there, then open the session log it points to.

## The supervisor won't start

**`Run this from the audit's folder: RUN-PROMPT.md is not here.`**
: Change to `audits/<name>/` and start it with `python3 ../../kit/supervise.py`.

**`RUN-PROMPT.md isn't ready: ...`**
: A `FILL IN` comment or a `{{PLACEHOLDER}}` is left in the run prompt. The message says which. Fill in the block, delete the comment, and start again. See {doc}`write-a-run-prompt`.

**`models.txt lists non-free models, which would be billed: [...]`**
: Remove those IDs from `models.txt`, or replace them with IDs that end in `:free`.

**`FileNotFoundError: ... 'opencode'`**
: OpenCode isn't on the `PATH` of the terminal running the supervisor. Open a new terminal, or add OpenCode's install folder to `PATH`, and check with `opencode --version`.

(troubleshoot-no-route)=

## Multipass can't reach the VM

**`multipass exec` fails with `No route to host` on macOS.**
: macOS may be blocking the terminal from the local network the VMs are on. Open System Settings, then Privacy & Security, then Local Network, and turn it on for your terminal app. Then test with a throwaway VM:

  ```bash
  multipass launch 24.04 --name audit-test
  multipass exec audit-test -- uname -m
  multipass delete audit-test
  multipass purge
  ```

  If it still fails, restart the Multipass service or the Mac and test again.

**`This Multipass has no snapshot command.`**
: Update Multipass. The sandbox needs snapshots to reset between runs.

## Sessions keep failing

**`progress unchanged` after several sessions.**
: The sessions ran but saved nothing. Open the latest `logs/session-<n>.log` and look at its last lines. Common causes: the model doesn't call tools reliably, or the session hit an error the agent couldn't get past. After three failed sessions the supervisor switches to the next model on its own; to skip a model for good, remove it from `models.txt`.

**`Rate limited. Waiting ... s.`**
: The supervisor backs off, from one minute up to 15, and retries. Nothing to do.

**`Daily free-model cap reached.`**
: The account has used its free requests for the day. The supervisor sleeps until five minutes past midnight UTC and carries on. See {doc}`choose-models`.

**`Tried every model. Waiting 30 min before starting the list again.`**
: Every model in the list failed three sessions in a row. Read the last session logs before letting it go round again: the problem may be in the run prompt or the machine rather than the models.

**A session ends with `timed out`.**
: A session ran longer than 90 minutes and was stopped. Usually a long sandbox command that never returned. The next session resumes from `PROGRESS.md`. If it keeps happening on the same page, look at that page's run log in `<name>/runs/logs/`.

## The agent stopped with `BLOCKED:`

The agent decided nothing more can happen without a person, and said why on the same line. Typical reasons are a sandbox it can't reach, a repository it can't clone, or a question every remaining unit depends on. Fix the cause, answer the question in `audit.json`, then start the supervisor again.

## GitHub access

**The agent records `gh` failures as limits.**
: The GitHub CLI isn't signed in, or its token can't read the repositories. Sign in with `gh auth login`, or export a read-only token as `GH_TOKEN` before you start the supervisor.

**An organization rejects the token.**
: Some organizations refuse fine-grained personal access tokens that last longer than a limit they set, for example 366 days. Create a token with a shorter expiry and read-only access.

## Related

- {doc}`../reference/supervisor`
- {doc}`run-and-monitor`
