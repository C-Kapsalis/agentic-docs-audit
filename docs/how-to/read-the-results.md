# Read the results and carry the audit on

An unattended run stops at the audit method's second gate: the agent has followed every reader's jobs through the pages and written the questions only a person can answer. The rest of the method, from direction to issues and the evidence deck, needs you.

## Read in this order

1. **`RUN-REPORT.md`**, in the audit folder. It names the open phase, gives the audit's numbers, says which gate packet to read first, ranks the problems by how many readers they stop, and lists the findings that most change the plan.
2. **The gate packet it names**, `<name>/GATE-1-PACKET.md` or `GATE-2-PACKET.md`. Each one holds what a person has to see before approving that gate, and the questions as a numbered round, each with what it unblocks and, for a decision, a recommended answer.
3. **`PROGRESS.md`**, for what became of each hypothesis you wrote in the run prompt.

Get the numbers from the method's script, not from the prose:

```bash
cd audits/<name>
S=../../skills/docs-audit-to-roadmap/scripts
python3 $S/audit.py count --file <name>/audit.json
python3 $S/audit.py render --file <name>/audit.json --out <name>/tables
```

`render` writes the job table, the build order and the open questions as Markdown files you can read or paste.

## Check before you rely on it

The agent is a model, not a newcomer to the product, and some of its evidence is reading rather than running. Before a finding goes anywhere:

- **Check the evidence label.** A `Works` that rests on `read` is a prediction. Only `ran` means the agent ran the page in the sandbox; its run record is in `<name>/runs/`.
- **Check the quote.** Each finding quotes the source file at a commit, with line numbers. Open the file at that commit and compare.
- **Check the run record.** It lists every command, the output as it came back, and any deviation, such as a renamed VM.

{doc}`../explanation/evidence` explains why.

## Answer the questions and pass the gates

The agent never approves a gate. When you've read a gate packet and agree, record the approval yourself in `<name>/audit.json`:

```json
"approvals": [
  {"gate": 1, "by": "<your name>", "date": "2026-12-20", "note": "Readers agreed; runs approved for the tutorial and deploy guides."}
]
```

Write the answers to the questions into the `answer` field of each question in `questions[]`. Then check the gate:

```bash
python3 $S/audit.py validate --file <name>/audit.json
python3 $S/audit.py gate 1 --file <name>/audit.json
```

## Carry on with the method

Phases 3 to 7 need direction from people, so they aren't meant to run unattended. Open the audit folder in an agent you work with interactively, give it the skill in `skills/docs-audit-to-roadmap/`, and start from `audit.py status`. Its reference file for each phase says what to ask and what to build.

The two outputs people see are built from `audit.json` by the scripts:

```bash
python3 $S/audit.py sheet --file <name>/audit.json --out outline.xlsx
pip install python-pptx
python3 $S/build_deck.py --file <name>/audit.json --out evidence.pptx --author "<your name, role>"
```

`sheet` writes CSV instead if `openpyxl` isn't installed.

## Draft issues

If the run reached far enough, draft issue texts are in `<name>/drafts/`, one Markdown file each. Nothing was filed. Read them, change what you need, and file the ones you agree with yourself.

## Related

- {doc}`../reference/audit-folder`
