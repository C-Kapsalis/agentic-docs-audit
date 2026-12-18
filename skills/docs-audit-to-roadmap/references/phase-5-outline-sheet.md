# Phase 5: the outline sheet and the review call

**Open question:** can the team challenge this row by row?

The sheet is the deliverable. Open it early (a draft is fine, with `--force`), and rebuild it whenever `audit.json` changes until people start commenting in it. After that the sheet is the record, and changes flow from the sheet back into `audit.json`.

## Build it

```bash
python3 scripts/audit.py validate --file <audit.json>
python3 scripts/audit.py sheet --file <audit.json> --out "<Product> docs outline.xlsx"
```

Five tabs come out:

| Tab | One row per | Columns |
|---|---|---|
| README | term | What the sheet is, the readers, sections and groups, priorities, work statuses, how to propose a change, how the team uses it, and the commits it was built from |
| The target version | page the set should end up with | Sidebar section, Group, Page, Reader, Today, Action, Priority (proposal), Work status, Owner, Target, Issue, Question for engineering, Answer, Notes |
| The frozen version, if any | page that stays as it is | Sidebar section, Group, Page, Known problems, Issue, Plan (proposal), Notes |
| Current pages | page published today | Sidebar section, Group, Page, What the pending change does to it, Describes, In the target outline?, Issue |
| Current questions | question or decision | Question or decision, Page it unblocks, Answer or decision, Owner, Target |

Priority and Work status have drop-downs. Proposal columns are tinted, so nobody mistakes them for decisions.

## Get it into Google Sheets

- If a Google Sheets or Drive connector is available in the session, create the spreadsheet there: one tab per CSV from `audit.py sheet --csv`, the header row frozen, the same tab names.
- Otherwise hand over the `.xlsx` and say: upload it to Google Drive, open it as a Google Sheet, and share it with comment access. Then put the link in the message to the team.

Either way, don't share it yourself unless asked.

## Before anyone sees it

- Read the README tab as someone who has never heard of the audit. Every term used in the other tabs is defined there.
- One fact per cell. A cell that needs "and" twice is two rows or a note.
- Every must-have row has a question or says why it has none.
- `Current pages` covers the whole inventory, and every row says whether the page is in the target outline.
- The sheet's numbers match `audit.py count`.

## The message that goes with it

Short, and built from what the person asked for. Three parts: the outline is in the sheet and it is a proposal; the few must-haves and why; what you need from them (comment on any cell, add a row to propose a page, answer the questions tab). Use `assets/review-call.md` for the call.

## The review call: 30 minutes

| Minutes | Do |
|---|---|
| 3 | Frame the direction from phase 3, in the words of whoever gave it |
| 5 | Walk the target tab in sidebar order. Open the deck only when someone asks why a row is there |
| 10 | Get the answers the must-haves wait for, from the questions tab |
| 7 | Confirm or change the must-haves. Fill `Owner` and `Target` live. A row with both becomes `Agreed` |
| 5 | Agree the mechanics: who reviews docs changes, and which branch gets what |

Ask them beforehand to read only the must-have rows. Leave the call with answers, owners and an order. Afterwards copy the answers, owners and statuses into `audit.json`, then rebuild the tables with `render`.

## Exit and gate 3

```bash
python3 scripts/audit.py gate 5 --file <audit.json>
```

Gate 3: the engineers have commented, every must-have has an owner, and every open question has an answer or an owner. Record who approved and when.

## Don't

- Don't send the deck in place of the sheet. On the first run the reviewer's comments landed on three slides out of twenty-one, and then he asked for a sheet.
- Don't mark a row `Agreed` without an owner. `validate` refuses it.
- Don't keep editing `audit.json` behind the team's back once they comment in the sheet. Reconcile first.
