# Audit folder

Everything one audit produces is in `audits/<name>/`. Git ignores the whole `audits/` folder.

```text
audits/<name>/
├── RUN-PROMPT.md          you, from new-audit.py
├── opencode.jsonc         you, from new-audit.py
├── notes/                 you
├── .venv/                 you, with python3 -m venv .venv
├── models.txt             supervisor, unless you write it first
├── logs/                  supervisor
│   ├── supervisor.log
│   └── session-0001.log, ...
├── PROGRESS.md            agent
├── RUN-REPORT.md          agent, last
├── upstream/              agent, if the run prompt has section 5b
│   ├── persona-language.md
│   ├── terms.md
│   └── product-vs-upstream.md
└── <name>/                agent
    ├── audit.json
    ├── WORKLIST.md
    ├── GATE-1-PACKET.md, GATE-2-PACKET.md
    ├── src/               cloned repositories
    ├── runs/              one record per sandbox run, and logs/
    └── drafts/            issue texts, never filed
```

## Files the agent writes

| File | Holds |
|---|---|
| `PROGRESS.md` | The open phase, the last unit done, the next three items, any sandbox run in progress, what each hypothesis became, and a timestamped log with one line per unit |
| `<name>/audit.json` | The audit itself, in the method's data format. Readers, paths, jobs, runs, findings, questions, decisions and limits. Checked with `audit.py validate` after every unit |
| `<name>/WORKLIST.md` | Every page in the inventory, and every "the code has it, no page mentions it" candidate, with a checkbox |
| `<name>/GATE-<n>-PACKET.md` | What a person needs to see before approving gate `n`, the open questions as a numbered round, and the output of `audit.py gate <n>` |
| `<name>/runs/<date>-<page>.md` | One sandbox run: the three numbers (minutes, steps, places stuck), the commands, the output as it came back, deviations, and what was inferred |
| `<name>/runs/logs/` | Long command output, inventories, and other logs the agent saved instead of reading whole |
| `<name>/drafts/issue-<n>-<title>.md` | Issue texts, written for a person to review and file |
| `upstream/*.md` | The upstream study: how upstream names its readers, terms that differ, and how the product differs from upstream |
| `RUN-REPORT.md` | The summary written at the end: where to start reading, the audit's numbers, the main problems and findings, and the first questions to answer |

The `audit.json` format is described in the skill's [audit.json reference](https://github.com/C-Kapsalis/agentic-docs-audit/blob/main/skills/docs-audit-to-roadmap/references/audit-json.md).
