# Agentic docs audit

Run a documentation audit with an AI agent, unattended, for hours, without it touching anything outside your machine.

The agent follows a written method ([`docs-audit-to-roadmap`](skills/docs-audit-to-roadmap/SKILL.md)): it maps who reads the docs and what they come to do, follows each of those jobs through the pages, runs the tutorials and how-to guides in a throwaway VM, and records every place a reader would stop, with the page quoted and the evidence labelled. It prepares the decisions a person has to make and stops there.

What's in the repository:

| Folder | What it holds |
|---|---|
| `kit/` | The supervisor that keeps the run going, the sandbox setup script, and templates for the run prompt and the OpenCode permissions |
| `skills/docs-audit-to-roadmap/` | The audit method the agent follows, with scripts that check its work |
| `.claude-plugin/` | The manifest that makes the repository a Claude plugin |
| `examples/` | Ready-made run prompts, built from public information |
| `new-audit.py` | Creates a folder for one audit under `audits/` |
| `docs/` | The documentation, built with Sphinx |

## Quick start

You need [OpenCode](https://opencode.ai) with an OpenRouter key, [Multipass](https://canonical.com/multipass), Python 3 and Git.

```bash
python3 new-audit.py spark --product "Charmed Apache Spark" --example charmed-apache-spark
# fill in the FILL IN block in audits/spark/RUN-PROMPT.md
bash kit/setup-sandbox.sh
cd audits/spark
python3 -m venv .venv
MAX_SESSIONS=1 python3 ../../kit/supervise.py      # smoke test, a few minutes
caffeinate -dimsu python3 ../../kit/supervise.py   # the long run, on macOS
```

The full walkthrough is in the [tutorial](docs/tutorials/first-audit.md).

## Use it as a Claude plugin

The same method runs in a conversation, with you approving each gate. In Claude Code:

```text
/plugin marketplace add C-Kapsalis/agentic-docs-audit
/plugin install agentic-docs-audit@agentic-docs-audit
```

Then ask Claude to audit a docs set. See [Install the plugin](docs/how-to/install-the-plugin.md).

## What it will and won't do

- It reads repositories, published docs and issues. It never files an issue, comments, pushes or opens a pull request: the run prompt forbids it, and the OpenCode permissions block the commands.
- It installs and runs things only inside Multipass VMs named `audit-*`.
- It uses free OpenRouter models only. The supervisor refuses a model list with a model that would be billed.
- It writes only inside its own folder under `audits/`, which Git ignores.
- It never approves its own work. Every decision is left as a question for a person.

## Documentation

Build the docs locally:

```bash
cd docs
make run
```

## License

Apache License 2.0, see [LICENSE](LICENSE). The documentation build files in `docs/` (the Makefile, `conf.py` and `_dev/`) and the workflows in `.github/workflows/` come from [canonical/sphinx-stack](https://github.com/canonical/sphinx-stack) 3.0 and keep their own license, GPL-3.0, in [docs/LICENSE.sphinx-stack](docs/LICENSE.sphinx-stack). The skill's [CREDITS.md](skills/docs-audit-to-roadmap/CREDITS.md) lists the projects its mechanics were adapted from.

This project is independent. It isn't affiliated with or endorsed by the publishers of the products in `examples/`.
