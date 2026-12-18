# Reading a page, writing a finding, wording a label

Use this whenever you judge a page or write something people will read. It builds on the `second-read-editor` skill. If that skill is installed, call it for the page reading and the final proofread. If not, apply the rules below by hand.

How a page should be written is second-read's subject, and its rules are not repeated here: which admonition to use and where it goes, what a code block holds, what belongs in a glossary, what each kind of page needs. They are in its `references/DOCUMENTATION.md` and `references/DOCUMENTATION-ARTIFACTS.md`. This file covers what an audit adds: reading for one reader and one job, recording the finding, and wording what people act on.

If the working folder, the one that holds `audit.json`, has a `house-rules.md`, read it before you judge a page. It holds this team's triage calls, and it wins over the defaults here. `references/house-rules.md` in this skill says what such a file contains.

## Read the page as its reader, in its real order

1. Decide which reader and which job you are reading for. A page can work for one reader and stop another.
2. Go through the page from the top. At **each step** ask the sequence question: *has the reader already been told how to get the file, key, name, address or variable this step needs?* If not, that is where they stop.
3. For every problem, capture four things:
   - the **exact passage**, quoted, with its line numbers
   - the **consequence** for the reader ("the bootstrap fails, because the cloud is registered under another name")
   - the **smallest edit** that fixes it. A moved prerequisite, a corrected name, one added check. Never invent a command or a default you haven't seen in the source or in a run. Before you propose a convention for the whole set (a glossary, links on terms, code font somewhere new), check it against the reader card's `arrives_with` and look at one rendered page with the change. A glossary that defines what every reader already knows, or a link on every occurrence of a term, is a fix the reviewers will send back
   - **required** (a checkable error) or **optional** (style or flow)
4. A page that works gets no finding. Zero findings is a valid result.
5. When a problem is one a machine could find (markup, a missing attribute, a link), stop and sweep the set for it before you write the finding (`sweeps.md`). The finding is then about the set, with the sweep's list.

Things to look for on a docs page:

| Kind | Example |
|---|---|
| Prerequisite arrives late or never | Step 4 uses a hostname the reader was never asked to create |
| The page assumes a machine the reader isn't on | A `localhost` address on a page whose deployment runs in a VM or a cloud |
| No way to tell slow from stuck | "Wait until all units are active", with no sample of normal output and no duration |
| The page stops before the product does anything | A tutorial that ends when the UI opens |
| Names and versions don't match between pages | An application called one thing in the tutorial and another in the backup guide |
| No clean-up | A cloud guide with no removal section and no cost warning |
| One wrong character | A command with a dash and a space where a flag was meant |
| It copies what another product's docs own | An install procedure for a dependency, pinned to an old release |
| The reason for a step has expired | "This workaround is needed because of this bug", and the bug was closed two years ago |
| A link loads and isn't what its text names | Three link texts on one page that open the same general page |
| One thing has several names | The sidebar, the page title and a heading name the page three ways. A heading calls a dashboard something the product's screen doesn't |
| A reference page is twenty sections with one skeleton | One section per component, each with the same sentence and a query that differs by one word. A table would show the one row that differs |
| The page sits with the wrong reader | A guide under "Use" whose every step needs administrator access |

Two things are **not** findings on a how-to or reference page, unless the team's `house-rules.md` says otherwise:

- A placeholder such as `<your-region>`. Readers of these pages know what one is. It becomes a finding when it sits past the visible edge of the code block (`markup_checks.py` reports `long-code-line`).
- No final "check that it worked" step. A check is a finding when it comes too early, shows no success state, or is missing in the middle of a procedure where the next step depends on it. A tutorial is different: it shows the result at each step. So is a job: it is finished only when the reader can tell.

## The finding record

Every finding goes in `findings[]` and, if long, in `findings/<page>-<short-title>.md` from `assets/finding.md`.

- `quote` is copied from the page. `change` is the smallest edit. `done_test` says how anyone can check the fix.
- `evidence` is `ran` or `read`. `branch` is the branch you read it on.
- `needs` says who can close it: `none`, `fact` or `decision`. If the finding repeats or strengthens something the page states about the product and you have not seen it in the source or a run for that version, it is `fact`.
- One finding asks for one decision or one pull request's worth of work. Split anything larger.
- Keep a separate list of small fixes that need no decision (a confirmed error with a known fix). They go straight to pull requests.

## Wording what people will act on

Sheet headers, priorities, issue titles, step names, questions. Check each against four standards: **purposeful** (it helps the person do something), **concise** (no word without a job), **conversational** (how you would say it to them), **clear** (one meaning).

- Start an issue title with the page and say the change: "Restore guide: add the PostgreSQL steps". Titles that only name a topic don't tell anyone what done looks like.
- Name a build step for the job it finishes: "Deploy", with "an operator gets from nothing to a signed-in user".
- Use the same word for the same thing in the sheet, the deck and the issues. Pick the words in `SKILL.md` and keep them.
- A question to engineering says what waits for the answer. A decision carries your recommended answer.
- Mark proposals as proposals: "Priority (proposal)".

Before anything goes to the team (issue texts, comments, the sheet's README, the method note, a message), put the final version through three passes, in this order:

1. `second-read-editor`: read it in the order the reader will meet it, and bring the person only the problems they have to settle.
2. `humanizer`: take out what reads as machine-written, without changing what it says.
3. `second-read-editor` again, as a proofread of what the second pass left.

If a skill is not installed, say which pass was skipped. Don't hand over text that went through none.
