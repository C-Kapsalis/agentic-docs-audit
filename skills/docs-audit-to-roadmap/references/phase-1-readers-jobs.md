# Phase 1: snapshot, readers, paths and jobs

**Open question:** who comes to these docs, and to finish what?

## Before your first message

Read first, then speak. Open the repository's docs folder, the home page, the tutorial index, any "why choose" page, the open pull requests that touch docs, and whatever notes the person pointed at. Your first message says in about 200 words what you found: the versions, the page count by section, who the docs say they are for, and anything that changes the job, such as a pull request about to rewrite half the set. End with the one question whose answer changes the most.

## Steps

1. **Confirm the two assumptions.** Ask once: is the set on the current docs tooling, and is the site at its final address? Record the answer in `snapshot.assumptions_confirmed` with who said it. If either is no, say that line numbers and addresses will go stale, and ask whether to continue anyway. Phase 1 stays open until both are true.
2. **Fix the snapshot.** Repository, each published branch as a version with its commit. If a pull request that rewrites the docs is about to merge, audit the set as it will be after the merge and say so in the version's `note`.
3. **Take the inventory.** `python3 scripts/audit.py inventory --docs <path-to-docs> --write --file <audit.json>`. Check the titles it found, fix sections it couldn't place, and delete rows for index pages that only list other pages if the team doesn't count them.
4. **Write a card per reader.** Take each line from what the docs say about their own audience, from product material, or from issues other people filed, and keep the source in mind for step 7. Fields: `who`, `arrives_with`, `first` (what they decide or get asked first), `looks_up`, `done_when`, `stopped_today`. Always add one reader with `kind: agent`: a coding agent or answer engine that arrives at one page with no history, can't see screenshots and acts on what the page says.
5. **List the jobs.** Take them from three places: the site's own sections, what the product's material says people do with it, and the kinds of page the site lacks. Check that together they cover the moments a reader picks the docs up: consider, adopt, use, integrate, adjust, troubleshoot. Word each job as the reader would: "Deploy on a cluster you already have".
6. **Write one path per reader.** The reader's question in their words, then the stops in order. A stop is a page they would open or one that should exist. Leave every `state` as `Unchecked`.
7. **Say where the readers come from.** Keep `source: sketched` unless the person has interviewed that reader. State in one line any mismatch between who the home page names, who the pages are written for, and whose experience the evidence will come from.
8. **List how the set names its readers.** `python3 scripts/markup_checks.py --docs <path-to-docs>` prints every sentence that says who a page is for. If one reader goes by several names ("administrators" on one page, "operators" on another, "users" with no word on whose), note it now. It becomes one finding for the set in phase 4, and the reader cards use the name you propose.

## What a good reader card looks like

```json
{"id": "op-run", "name": "Operator, running it", "kind": "human", "source": "sketched",
 "who": "The same person weeks later, owning a shared service",
 "first": "A team needs a workspace. A pipeline needs a token. A unit is blocked.",
 "looks_up": "Identities, grants per workspace, token lifetimes.",
 "done_when": "The team logs runs in its own workspace only",
 "stopped_today": "Facts sit inside how-to pages. No page covers failures."}
```

`done_when` is something you could observe. "Understands the product" is not a `done_when`.

## Choosing what gets a hands-on run

Propose the runs. A person approves them at the gate, because each costs hours.

- Every entry point: the first tutorial, and the first deploy path of each kind of reader.
- Every stop that three or more paths pass through.
- Anything a pending pull request claims to have fixed.

## Exit and gate 1

```bash
python3 scripts/audit.py validate --file <audit.json>
python3 scripts/audit.py gate 1 --file <audit.json>
```

Show the person the reader cards, the paths and the proposed runs, and ask for approval in one numbered round. Record it: `{"gate": 1, "by": "<name>", "date": "<date>", "note": "<what they changed>"}`.

## Don't

- Don't rank pages or write findings yet. There is nothing to rank against.
- Don't present a sketched reader as a researched one.
- Don't fill a path with the pages you hope exist. A stop with no page is a stop, and its state will be `Missing`.
