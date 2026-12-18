# Run prompt

`RUN-PROMPT.md` is the brief every session reads in full before it does anything. It's made from `kit/RUN-PROMPT.template.md`, or from an example. Sections marked "fill in" have `FILL IN` comments in the template.

| Section | Fill in | What it controls |
|---|---|---|
| 1. Hard limits | No | Six rules that outrank everything else: reads only, no messages, issue texts stay drafts on disk, no approvals, no web search, installs only in `audit-` VMs, one VM at a time |
| 2. Every session | No | Resume from `PROGRESS.md`, check the open phase with `audit.py status`, do at most 12 units of work, save, and end with a status line |
| 3. A unit of work | No | What counts as one unit, what to update after each, how to keep context small, quoting from source files, retrying failures, asking questions |
| 4. The product | Yes | The docs repository, the published site, which versions to audit in full, and your answers to the method's opening questions |
| 5. What I already know | Yes | Your notes, the readers to start from and which matter most, and your hypotheses |
| 5b. Upstream study | Yes, or delete | Upstream docs to read for words, definitions and differences, and the three files the agent writes from them |
| 6. Sandbox runs | Partly | How runs happen, waits are handled and runs recorded (fixed); which pages get a run, in what order, and what isn't approved (fill in) |
| 7. How far to go | No | Prepare every gate, pass none; continue through phase 2; stop after the Gate 2 packet |
| 8. Files | No | The files the agent keeps in the audit folder |
| 9. Done means | No | The checklist the agent completes before writing `RUN-REPORT.md` and printing `RUN-COMPLETE` |

## Placeholders

`new-audit.py` fills these in. The supervisor refuses to start if any are left.

| Placeholder | Becomes |
|---|---|
| `{{PRODUCT}}` | The `--product` value |
| `{{SLUG}}` | The audit's name, used for the folder that holds `audit.json` |
| `{{SKILL_DIR}}` | The absolute path of `skills/docs-audit-to-roadmap` |

## Status lines

Section 2 requires every session to end with exactly one of `SESSION-DONE: more work remains`, `RUN-COMPLETE` or `BLOCKED: <one line>`. {doc}`supervisor` describes what the supervisor does with each.

## Changing a running audit's prompt

Sessions read the prompt from disk at their start, so an edit applies from the next session. Changes to sections 4 to 6 are safe at any time. Avoid changing sections 1 to 3 mid-run: earlier sessions recorded their work under the old rules.
