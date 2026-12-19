# Agent permissions

Each audit has an `opencode.jsonc` made from `kit/opencode.jsonc.template`. Its `permissions` list decides what the agent may run, fetch and write. OpenCode applies the **last** rule that matches, so each group starts with a broad rule and ends with its exceptions. No rule is set to "ask": in an unattended run, a prompt for permission would stall the session.

The file is written for OpenCode's V2 configuration keys (`permissions`, `providers`, `compaction`). Check them against your OpenCode version before a long run; the `$schema` line lets your editor flag a key it doesn't know.

## Shell commands

| Rule | Effect |
|---|---|
| `*` | Allowed, unless a later rule matches |
| `gh *` | Denied |
| `gh issue list *`, `gh issue view *`, `gh pr list *`, `gh pr view *`, `gh pr diff *`, `gh repo view *` | Allowed: read-only GitHub |
| `git push *`, `git remote *` | Denied |
| `brew *`, `apt *`, `apt-get *`, `sudo *`, `snap *`, `juju *`, `kubectl *`, `pip install *`, `pip3 install *` | Denied: nothing is installed or deployed on the host |
| `.venv/bin/pip install *` | Allowed: packages go into the audit folder's own virtual environment |
| `multipass *` | Denied |
| `multipass list*`, and `exec`, `info`, `start`, `stop`, `restore`, `delete` on `audit-*` | Allowed |
| `multipass launch * --name audit-*` | Allowed: a tutorial's own VM, renamed |
| `multipass transfer *`, `multipass purge` | Allowed |
| `multipass delete audit-sandbox*` | Denied: the sandbox and its clean snapshot stay as you made them |
| `multipass shell *` | Denied: interactive, would stall the session |
| `rm -rf /*`, `rm -rf ~*` | Denied |
| `chmod *`, `chown *` | Denied |

## Web pages

| Rule | Effect |
|---|---|
| `*` | Denied, search engines included |
| `https://<host>/*` for each allowed host | Allowed. `github.com` and `raw.githubusercontent.com` always, plus the hosts given when the audit was created |

## Files

| Rule | Effect |
|---|---|
| `edit` on `*` | Denied |
| `edit` on `**`, with `../**` and `/**` denied | Allowed inside the audit folder only: paths are matched relative to it |
| `external_directory` on `*` | Allowed: the agent reads the skill outside its folder |

## Other settings in the file

| Key | Value | Why |
|---|---|---|
| `model` | `openrouter/<primary model>` | Only used when you run OpenCode interactively in the folder. The supervisor passes `--model` on every session |
| `compaction.auto` | `true` | A safety net. Sessions end after 12 units of work, so they rarely reach compaction |
| `compaction.keep.tokens` | `24000` | How much recent context survives a compaction |
| `providers.openrouter.models.<primary>.limit.context` | `200000` | Treats the primary model's window as 200,000 tokens, so compaction starts before responses slow down |

## What the rules don't cover

Shell rules match command text. A command that reaches the same effect another way, for example through a script the agent writes, isn't caught by a pattern. The run prompt forbids the same actions in its hard limits, and the sandbox keeps installs off the host; {doc}`../explanation/containment` explains how the layers fit together.
