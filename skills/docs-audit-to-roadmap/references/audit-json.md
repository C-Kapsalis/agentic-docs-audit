# audit.json: the data contract

One file holds the audit. People and agents write to it. The scripts only read it, except `inventory --write`. Run `audit.py validate` after every edit. A small, made-up example is `assets/example/audit.json`.

## Top level

| Key | What it holds | Filled in phase |
|---|---|---|
| `product` | Product name | 1 |
| `snapshot` | `repository`, `date`, `contacts`, `versions[]`, `assumptions_confirmed` | 1 |
| `readers[]` | Reader cards | 1 |
| `paths[]` | A reader's question and the stops they would pass | 1, states in 2 |
| `jobs[]` | The job table: one job, one result per version | 1, results in 2 |
| `runs[]` | Hands-on sessions | 2 |
| `pages_today[]` | The page inventory, which becomes the "Current pages" tab | 1, finished in 5 |
| `guidance[]` | Direction received and its implication | 3 |
| `questions[]` | Questions and decisions, with what each unblocks | 3 onward |
| `causes[]`, `rules[]` | Why pages break, and the rules for the set | 4 |
| `outline[]` | Target pages, which become the version tab of the sheet | 4, agreed in 5 |
| `frozen[]` | Pages of a version that stays as it is | 4 |
| `findings[]` | One per defect or proposal | 2 to 4 |
| `build_order[]`, `lanes` | Steps, plus `parallel` and `parked` lanes | 6 |
| `issue_titles` | Optional map of `"#12": "short title"` for the deck | 6 |
| `decisions[]` | Decision, outcome, by, date, unblocks | 3 onward |
| `approvals[]` | `{gate, by, date, note}` | at each gate |
| `limits[]` | Sentences for the method note | 7 |
| `deck` | `title`, `subtitle`, `author`, `summary[]` (up to five sentences), `build_note` | 7 |

## Records

```json
"snapshot": {
  "repository": "org/repo", "date": "2026-01-15", "contacts": ["name"],
  "versions": [{"id": "v3", "label": "Product 3", "branch": "main", "commit": "5a6cee3", "note": "with PR #12 applied"}],
  "assumptions_confirmed": {"tooling_current": true, "site_final": true, "by": "name", "date": "2026-01-15"}
}

"readers": [{"id": "op-deploy", "name": "Operator, deploying", "kind": "human", "source": "sketched",
  "who": "", "arrives_with": "", "first": "", "looks_up": "", "done_when": "", "stopped_today": "", "set_aside": false}]

"paths": [{"id": "P1", "reader": "op-deploy", "question": "How do I deploy this on the cluster we already have?",
  "ends": "Ends adapting a tutorial to their own cluster.",
  "stops": [{"name": "Prepare a cluster", "page": "how-to/prepare.rst", "state": "Interrupted",
             "reason": "Pinned to old versions.", "evidence": "ran", "run": "R1",
             "finding": "F1", "issue": "#12", "outline_page": "Deploy on your own cluster"}]}]

"jobs": [{"id": "J1", "reader": "op-deploy", "job": "Deploy on a cluster you already have",
  "results": {"v3": {"state": "Missing", "reason": "Only an EKS guide exists.", "evidence": "read"}}}]

"runs": [{"id": "R1", "date": "2026-01-10", "path": "Get started tutorial", "version": "v3", "file": "runs/2026-01-10-tutorial.md", "by": "name"}]

"pages_today": [{"section": "How-to", "group": "Deploy", "page": "Deploy to EKS", "path": "how-to/deploy-eks.rst",
  "pending_change": "Rewritten by PR #12", "describes": "v3", "in_outline": "Yes", "issue": ""}]

"guidance": [{"direction": "Start fresh with version 3.", "implication": "Version 2 is frozen.", "from": "manager", "date": ""}]

"questions": [{"id": "Q1", "kind": "fact", "question": "Which command creates the first user?",
  "unblocks": "Tutorial ending", "recommended": "", "answer": "", "owner": "", "target": ""}]

"causes": [{"id": "C1", "cause": "Facts sit inside procedures", "effect": "", "example": "", "inherited_by_new_pages": true}]
"rules":  [{"id": "RU1", "rule": "Every path ends with a check", "detail": "", "broken_where": "", "from": "finding"}]

"outline": [{"version": "v3", "section": "How-to", "group": "Deploy", "page": "Deploy on your own cluster",
  "reader": "op-deploy", "reader_label": "", "today": "Missing", "action": "New", "action_note": "",
  "priority": "Must-have", "status": "Proposed", "owner": "", "target": "", "issue": "#14",
  "question": "Q2", "question_text": "", "answer": "", "notes": ""}]

"frozen": [{"version": "v2", "section": "How-to", "group": "Manage", "page": "Back up", "known_problems": "", "issue": "", "plan": "Left as is", "notes": ""}]

"findings": [{"id": "F1", "page": "how-to/prepare.rst", "lines": "12-40", "branch": "main",
  "quote": "exact text from the page", "evidence": "ran", "consequence": "what happens to the reader",
  "change": "the smallest edit that fixes it", "required": true, "needs": "none", "waits_for": "",
  "done_test": "how to check it is fixed", "found_by": "", "repository": "",
  "triage1": "P1", "triage2": "", "issue": "", "held_because": ""}]

"build_order": [{"step": 1, "name": "Deploy", "finishes": "what a reader can do when it is done", "issues": ["#14"], "needs": ""}]
"lanes": {"parallel": [{"name": "v2 fixes", "issues": ["#9"]}], "parked": [{"issue": "#3", "why": ""}]}
```

## Allowed values

| Field | Values |
|---|---|
| `state` | `Works`, `Interrupted`, `Missing`, `Wrong version`, `Unknown`, `Not applicable`, `Unchecked` |
| `evidence` | `ran`, `read`, `unchecked` |
| reader `kind` | `human`, `agent` |
| reader `source` | `sketched`, `interviewed` |
| question `kind` | `fact` (someone knows the answer), `decision` (someone has to choose) |
| outline `section` | `Tutorial`, `How-to`, `Reference`, `Explanation` |
| outline `action` | `New`, `Rewrite`, `Keep`, `Link out`, `Retire` |
| outline `priority` | `Must-have`, `Next`, `Later` |
| outline `status` | `Proposed`, `Agreed`, `In progress`, `In review`, `Published` |
| finding `triage1` | `P1` stops a reader, `P2` slows or misleads, `P3` structural |
| finding `needs` | `none` (the author can close it), `fact` (waits for an answer only engineering has), `decision` (someone has to choose) |
| rule `from` | `guidance`, `finding` |

## What `validate` enforces

- `Works`, `Interrupted` and `Wrong version` need `ran` or `read`. `Missing` needs `read`, with the search terms in `reason`.
- Every state except `Unchecked` and `Not applicable` needs a one-line `reason`.
- A finding needs `page`, `quote`, `consequence`, `change`, `done_test`, `branch`, an evidence label, and `required` as true or false.
- A finding's `needs`, when given, is `none`, `fact` or `decision`. Findings without one are counted in a warning. A `fact` or `decision` finding with an empty `waits_for` gets a warning.
- A finding that rests on `read` and says in its `consequence` that something fails, breaks or errors gets a warning: run it, or say what the source shows.
- An issue number shared by findings with different `needs`, or in different `repository` values, is an error: one change can't close it.
- An outline row with a status past `Proposed` needs an `owner`.
- Every question says what it `unblocks`. A `decision` without a `recommended` answer gets a warning.
- Every id that is referenced exists: readers, versions, runs, findings, questions.

Two optional finding fields: `found_by` names the sweep and kind that produced a set-wide finding (for example `markup_checks: default-role`), so the count in its issue can be reproduced. `repository` is for a finding whose fix lives in another repository than the snapshot's.

`audit.py verify --docs <tree> [--branch B]` is separate from `validate`: it opens each finding's page in a source tree checked out on the finding's branch and reports whether the quote is at the stated lines, elsewhere on the page, or gone.
