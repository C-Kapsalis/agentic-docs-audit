# Phase 2: follow each job through the pages

**Open question:** where does each job end today?

The test is the same for every job: **copy, run, and it works.** Pick the job, follow the pages in order to the end, and mark where it ends: with something that works and a way to check it, or in one of the other states.

## Two ways to check, and they are never mixed up

| Label | Means | You may write |
|---|---|---|
| `ran` | Someone followed the page on a real machine, and the commands and output are in a run record | "The page works", "the command fails with ..." |
| `read` | The page was compared with the product's source | "The name on the page doesn't exist in the source", "no page covers this" |
| `unchecked` | Nobody looked | Nothing about the page |

Source agreement never becomes an executed run because the text is consistent. A corrected command is still `unchecked` until someone runs it.

The words follow the label. On a `read` you may write that the page and the source disagree. You may not write that the command fails, breaks or errors, in a reason, a consequence, an issue title or a done-test. A command with a placeholder in it can look like a syntax error and run once the placeholder holds a real value. `validate` warns about failure words in a finding that rests on a read.

## Runs

The person runs. You prepare, and you record.

- Before the run, give them `assets/run-record.md` and the list of stops on the path.
- Ask for raw material: commands as typed, errors as shown, how long each wait took, where they stopped. Don't tidy error text.
- Write one file per session in `runs/`, add it to `runs[]`, and set `run` on every stop and job result that rests on it.
- If you have a sandbox where the product can run, you may run paths yourself. Say so in the record, and keep `by` honest.
- Before the run, compare the machine with what the page asks for and write the difference in the record. A stall on a machine below the stated size is a finding about the page only if the page gave no size.
- When a run stalls, ask for the system's own account before anything is torn down: its status output, its events, and the logs of the part that is stuck. "It stayed in maintenance" gives an engineer nothing to diagnose.
- Note what the path installs on the runner's own machine, and whether the clean-up removes things that were there before.

A newcomer to the product gives the best evidence. Say whose run it was.

## Reading the rest against the source

For pages nobody ran, compare in **three directions**:

- **Docs to code.** For each page: component and application names, commands and their flags, options, ports, versions, prerequisites, steps that are empty or point to the wrong place. Use the reading rules in `reading-a-page.md`.
- **Code to docs.** List what the code has and no page mentions: configuration options, interfaces or endpoints, actions, supported versions. Each one is a candidate `Missing` stop on someone's path.
- **Docs to the outside.** Links, and reasons that can expire. See below.

A page that repeats what another page says is not checked against the source by that. When a page states a limit ("must be named", "only works with", "not supported"), look for it in the source or in a run on that version. If you can't find it either way, it is a `fact` question for phase 3, and the finding's `needs` is `fact`.

## Sweep the set

The first page that shows a defect a machine could find is a reason to check every page and every version, before the finding is written. Follow `sweeps.md`. In short:

```bash
python3 scripts/markup_checks.py --docs <docs> --label "<branch at commit>" --md markup-<branch>.md
python3 scripts/link_report.py --docs <docs> --label "<branch at commit>" --md links-<branch>.md --probe
python3 scripts/troubleshooting_candidates.py --docs <docs> --troubleshoot <page> --md candidates-<branch>.md
```

Run each on every published branch. A finding from a sweep names the sweep, and its list and count are the sweep's output.

## Docs to the outside

- **Links.** A redirect is not a pass. For each external link ask three things: does it load, where does it land, and is that the page the link text names? `link_report.py --probe` answers the first two and narrows the third: it flags a landing address that dropped the page's name, several addresses that now land on one, and one address under several link texts. The third question is yours. It also says what share of the links the project's own check skips. If that share is large, say so before you trust "the link check passes".
- **Reasons that can expire.** Collect every place a page gives an outside reason for an extra step or a pinned version: a link to an issue inside a warning, "due to this bug", a pre-release channel or tag, a tool the page tells the reader to install. For each, record the state today and the date you read it. A closed issue doesn't show that the fix is in the version the page documents, so whether the step can go is a `fact` question.
- **Pages that lean on a page.** Before you propose removing a prerequisite or a step, search for pages that send their readers to it for that.

For the agent reader's path, follow `agent-reader.md`.

## Filling the two tables

- **Paths**: set `state`, `reason` (one line a stranger can follow) and `evidence` on every stop.
- **Jobs**: one result per version. When a version is being replaced, compare both, because the comparison is often what decides the direction in phase 3.

State guide:

| State | Use it when |
|---|---|
| `Works` | The page gets the reader to the next stop. For the last stop of a path, the reader can tell that it worked |
| `Interrupted` | The page exists and the reader can't finish on it |
| `Missing` | No page exists. `reason` names what you searched for |
| `Wrong version` | The page describes another version of the product |
| `Unknown` | The answer depends on a question someone else has to answer |
| `Not applicable` | The job doesn't exist for this version |

`troubleshooting_candidates.py` lists the failures the guides already describe. Bring the strong ones with no remedy to phase 3 as questions, and the rest as candidates for the troubleshooting page. They are candidates: nothing in the list shows that a reader met them.

Then group what stopped people into themes. Each theme lists the runs it showed up in and ends with a "how might we" question. Themes feed the causes in phase 4.

## Exit

```bash
python3 scripts/audit.py validate --file <audit.json>
python3 scripts/audit.py count --file <audit.json>
python3 scripts/audit.py gate 2 --file <audit.json>
```

Report with `count`'s numbers only, for example "the version 3 pages finish 2 of 16 jobs". Name what is still `Unchecked` and add it to `limits`.

## Don't

- Don't write `Works` for a page nobody ran without saying it rests on a read. `validate` lists every such case.
- Don't merge two different problems into one stop reason. One line, one cause.
- Don't start proposing page changes. This phase describes today.
- Don't write a finding about one page for a defect the sweep shows on forty.
