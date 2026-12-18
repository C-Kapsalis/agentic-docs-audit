# Phase 6: issues and build order

**Open question:** in what order does the work finish jobs?

## Issues

- Rewrite each agreed finding or outline row into the **repository's own issue forms**. Read the forms first (bug, enhancement, task) and use their fields. Copy in the engineering contacts the team named.
- One issue asks for one decision, or for one pull request's worth of work. Test it: could one person close it with one change, in one repository, without waiting for anyone? If not, cut it:
  - Work in another repository is that repository's issue, linked from this one. "Do the same in the sister sets" is never a checklist item.
  - Something only another team can supply (an asset, a fix to a redirect, data) is a prerequisite issue.
  - A finding whose `needs` is `fact` or `decision` is a question, and an issue of its own if it outlives the round. It never sits in a list of fixes.
  - Group mechanical defects by the check that finds them ("text in the default role"), one issue per check per repository, covering every version. Don't group by symptom ("rendering problems"): that issue has no last item.
- An issue's lists and counts are a sweep's output, pasted. Name the sweep in the issue, so the person who fixes it can run the same check to show it is done.
- File an issue when its sweep is complete. If you are still finding items of the same kind, it is too early.
- After filing, a correction edits the issue's body. A new kind of problem is a new issue. If the comments replace items in the body, someone who opens the issue later has to replay them to learn what is being asked.
- Every issue names its branch and carries the finding's `done_test` as its definition of done.
- When a requirement depends on something outside the docs (data another team owns, a product change), file the prerequisite as its own issue and mark the issues that wait for it as blocked.
- Confirmed defects with a known fix can be filed as soon as they are found. Structural proposals wait for gate 2.
- Issue text is prose people act on. Put it through the review in `reading-a-page.md` ("Before anything goes to the team") before you hand it over.
- The person files. You draft. After filing, put the number in the finding's `issue`, in the outline row and in the sheet. A finding that won't be filed gets `held_because`.

Add a short title for each issue to `issue_titles`, so the deck can list them.

## Build order

A few steps, each named for the job it finishes. Five is typical.

```json
{"step": 2, "name": "Deploy",
 "finishes": "An operator gets from nothing to a signed-in user and a logged run, by the tutorial or on their own cluster.",
 "issues": ["#87", "#74"], "needs": "The answer to Q3"}
```

Rules:

- `finishes` is something a reader can do when the step is done. "Improve the how-to guides" is not a step.
- The first step is usually the plumbing that everything else lands on: versions published, tooling aligned on every branch.
- Order the rest by reader priority from the guidance, then by what the most pages wait for.
- An issue that waits for a `fact` or a `decision` goes on the step its answer unblocks, with the question in `needs`, or in `parked` with the question as the reason. It doesn't share a step with fixes as if it were ready.
- **Place every open issue.** On a step, in a `parallel` lane (for example fixes to a frozen version that are already built), or `parked` with a reason. `gate 6` lists every issue that has no place. An issue with no place is a question for the team.
- Give no dates unless someone has set the capacity. Say what the sizes depend on.
- Don't list work as finishable by one person if it needs a reviewer or another merge.

## Decisions

Keep `decisions[]` current: the decision as a question, the outcome, who made it and when, and what it unblocks. The deck's last content slide is built from it, and it is what a reviewer reads first.

## When the team argues about process

If the plan depends on an open question about how docs changes travel (backports, versions, which branch gets a fix), **test it before debating it**:

1. Read the automation in the repository: the workflows, the bot's configuration, the labels.
2. Try the operation on a local copy: cherry-pick or apply each pending change to each branch.
3. Report a table: what applies cleanly, what conflicts, and what would fix the conflict.
4. Propose one rule and put it in the questions tab as a `decision` with your recommended answer.

Label the whole thing as a local test. The repository's own checks and a published build were not run.

## Exit and gate 4

```bash
python3 scripts/audit.py render --file <audit.json> --out <folder>
python3 scripts/audit.py gate 6 --file <audit.json>
```

Gate 4: a person files the issues, or tells you to. Record it.
