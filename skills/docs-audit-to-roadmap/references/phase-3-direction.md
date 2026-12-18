# Phase 3: direction

**Open question:** given where the product is going, what is this plan for?

This phase is the one most likely to change the plan. On the first run of the method, the findings covered a version that was about to be replaced. One conversation with the person who sets priorities turned the plan into "freeze the old version, start fresh on the new one, operators first".

## How to ask: numbered rounds

Keep every question in `questions[]`. Print a round with `python3 scripts/audit.py questions`.

- **Facts are yours.** Before a question goes to a person, try the repository, the code, the open pull requests and the issue tracker. Only ask what none of them answers.
- **Kinds.** `fact`: someone knows the answer ("which command creates the first user?"). `decision`: someone has to choose ("keep the cluster page or retire it?").
- **A decision carries your recommended answer** in `recommended`, worded so that "yes" accepts it.
- **Every question says what waits for it** in `unblocks`: the page, the issue or the step.
- **Ask the frontier only.** A question whose answer depends on another open question belongs to a later round.
- **One round per message.** Then wait. When answers arrive, write them into `answer`, with `owner` if someone took it, and work out the next round.

Format of a round, as the script prints it:

```text
**Q1 (Q3, fact)**: Which ways of deploying version 3 are supported? The tutorial applies Terraform code kept under a tests/ directory.
- Waits for the answer: Deploy on your own cluster

**Q2 (Q9, decision)**: Cluster page: keep or retire?
- Waits for the answer: Prepare a cluster (#12)
- Recommended answer: Retire it, and link to the Kubernetes docs for cluster set-up.
```

## Round 1, to the engineering contacts

1. Which versions will the docs describe, and how are they versioned and published?
2. Which open pull requests rewrite or remove pages in this audit?
3. What changes in the next release that would make a fix pointless?
4. Who reviews docs changes, and who can answer the product questions that the pages wait for?
5. Which of these still hold, and for which version? List every `fact` question from phase 2: the limits the pages state and you couldn't find in the source, the workarounds whose reasons may have expired, the strong troubleshooting candidates with no remedy.

## Round 2, to whoever sets priorities

Bring the job counts from `audit.py count`, the paths, and the three or four findings that matter most. Ask what the plan should be for. Then record **what they said and what it changes**, one row each, in `guidance[]`:

| `direction` (their words, as close as you can) | `implication` (what it does to the plan) |
|---|---|
| "Start fresh with version 3 and leave version 2 as it is." | Version 2 is published as its own version and frozen. The next deliverable is an outline for version 3, must-haves first. |
| "State hard requirements. Don't repeat what other documentation owns." | Two rules for every page: requirements up front, and link out where another product owns the instructions. |

Rules for this table:

- Every row has an implication. Guidance that changes nothing in the plan doesn't belong here.
- Readers, versions and pages that the direction sets aside stay in the record. Mark the reader `set_aside: true`, move the version's pages to `frozen[]`, and keep their issues open. Say where they went.
- If the direction contradicts a finding, say so in the same conversation. Don't quietly drop the finding.

## Then

- Give every finding a `branch`, and re-read the page on that branch. A finding made on one branch can be wrong on another, where the page is an older or newer version. Then run `python3 scripts/audit.py verify --docs <tree on that branch> --branch <branch>`: it checks that each quote is on its page at its lines.
- Re-check the product fact for that version, not only the text. A limit that holds on the older version may be gone on the newer one while both pages still state it. Then the finding on the newer branch is "remove the limit", and the finding on the older one is something else.
- When the same finding applies to two versions, pair the places by section and position, and list each version's line. Don't pair by identical text: one changed word makes a shared problem look like it exists on one version only.
- Record decisions in `decisions[]` with who made them and what each unblocks.

## Exit and gate 2

```bash
python3 scripts/audit.py gate 3 --file <audit.json>
```

Gate 2 is the direction itself: the person who sets priorities confirms the guidance table as you wrote it. Record `{"gate": 2, "by": ..., "date": ..., "note": ...}`.

## Don't

- Don't file structural proposals before this gate. Confirmed defects with a known fix can go ahead.
- Don't turn a guess about the roadmap into a row of guidance. Only what a person said goes in.
