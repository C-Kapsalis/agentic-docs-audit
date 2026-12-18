# Phase 4: causes, rules and the target outline

**Open question:** what structure stops the same problems from coming back?

A list of broken pages invites page fixes. This phase asks why the pages broke, turns the answer into rules, and only then says which pages the set should have.

## 1. Causes

Reduce the themes from phase 2 to a few causes. Four is typical. Each cause gets:

- `cause`: a short name ("Facts sit inside procedures")
- `effect`: what it does to a reader ("A reader who needs a fact has to find the procedure that mentions it")
- `example`: one case from the pages, specific enough to look up
- `inherited_by_new_pages`: the test. **Would a page written tomorrow inherit this cause?** Check it against the newest pages, including any in an open pull request. If new pages already show it, the proposal has to be a structure, because page fixes won't hold.

Causes seen on the first run, as a starting list to test against your set, never to copy in:

1. Pages are cut by platform, so a job crosses pages that don't join.
2. Facts sit inside procedures, so there is nothing to look up.
3. Whole kinds of page don't exist: reference, troubleshooting, security.
4. Pages copy what another product's docs own, and the copy ages.

## 2. Rules

Turn the guidance (phase 3) and the causes into a short list of rules for the set. Six is plenty. For each:

- `rule` and `detail`: "Every path ends with a check", "such as a signed-in user or a logged run"
- `broken_where`: one place where today's pages break it
- `from`: `guidance` or `finding`, so people can see which rules were asked for and which you are proposing

## 3. The target outline, by reader

For each reader the direction kept, list the pages the set should end up with. One row per page in `outline[]`:

| Field | How to fill it |
|---|---|
| `section`, `group` | The docs section, and for how-to pages the job group (evaluate, prepare, deploy, manage, integrate, use, learn) |
| `reader` | The reader id. Use `reader_label` when a page serves two readers |
| `today` | What exists now, in one line: "Missing", "Exists. Ends with a link", "The two pages describe the old storage" |
| `action` | `New`, `Rewrite`, `Keep`, `Link out` (another product's docs own it), `Retire`. Put any qualifier in `action_note` |
| `priority` | `Must-have` for the first draft, `Next`, `Later`. Keep the must-haves few: four on the first run, out of twenty-one |
| `question` | The id of the question this page waits for, or `question_text` for a one-off |
| `issue` | The issue, once there is one |

Pages of a version that the direction froze go in `frozen[]`, with their known problems and "Left as is", or with the fix that is already built.

Every `Interrupted`, `Missing` or `Wrong version` stop on a path must point somewhere: `finding`, `issue` or `outline_page`. A stop with none is a new finding or a new outline row. `gate 4` lists them.

## 4. Findings and two triages

Write the findings (see `reading-a-page.md`). Before triage, give each one a `needs`:

| `needs` | The finding can be closed by | It goes |
|---|---|---|
| `none` | The author, from the page and the source | Into a fix issue |
| `fact` | An answer only engineering has: what the product does, whether a limit still holds | Into `questions[]`, with `waits_for` on the finding. Its proposed change starts "Confirm, then ..." |
| `decision` | Someone choosing | Into `questions[]` with your recommended answer |

A fix issue holds `none` findings only. `validate` refuses an issue that mixes them, because one change can't close it.

Then triage twice, because the two questions give different orders.

1. **Does the page stop a reader?** `triage1`: `P1` stops them, `P2` slows or misleads them, `P3` is structural.
2. **Where does it sit in the target outline?** In `triage2`, answer three things in a line: where the page sits in the outline, how many other pages wait for it, and whether the page will outlive the current product version.

Say what moved between the triages and why. On the first run a missing deploy guide went from P2 to first in line, because nine pages waited for it.

## Exit

```bash
python3 scripts/audit.py validate --file <audit.json>
python3 scripts/audit.py gate 4 --file <audit.json>
```

There is no approval at this point. The outline is agreed in phase 5, in the sheet.

## Don't

- Don't write a cause without an example a reviewer can open.
- Don't promote everything to must-have. `validate` warns when more than a third of the rows are.
- Don't design pages here. An outline row says which page, for whom, and what happens to it.
- Don't turn a limit the pages state into a rule or a stronger warning before someone has confirmed it for that version.
