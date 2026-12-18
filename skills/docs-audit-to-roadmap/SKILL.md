---
name: "docs-audit-to-roadmap"
description: Drives a documentation-set audit from first read to an agreed plan - reader paths, job tests, direction, outline sheet (xlsx or Google Sheet), issues, build order and an evidence deck (pptx). Use for "audit these docs", "plan the docs refactor", "are our docs agent-ready", or when an audit.json exists.
---

# Docs audit to roadmap

Take one product's documentation set from "nobody has looked at it end to end" to a plan the team has challenged and agreed. Everything lives in one file, `audit.json`. Scripts check that file against the method's rules, say which phase is open, count from the data, and build the two things people see: the **outline sheet** and the **evidence deck**.

- **IS:** an audit of a docs set by reader and job, for human and agent readers, ending in an outline sheet, issues on a build order, and a deck that holds the evidence.
- **IS NOT:** prose editing of single pages (use `second-read-editor`), a tooling upgrade or a site move (do those first), a style-guide lint, or product marketing.

The outline sheet is the deliverable. The deck is the evidence behind it. Reviewers comment on the direction and the decisions and skip the analysis, so the sheet is what gets agreed.

## Start every session here

```bash
python3 scripts/audit.py status --file <folder>/audit.json
```

It prints the open phase, its open question and what is still missing. Say both to the person in your first message, then read **only** that phase's reference file. No `audit.json` yet: `python3 scripts/audit.py init --product "<name>" --dir docs-audit/<product>`.

```text
Progress:
- [ ] Phase 1  Snapshot, readers, paths and jobs      -> Gate 1: a person approves the readers and what gets a hands-on run
- [ ] Phase 2  Follow each job through the pages
- [ ] Phase 3  Direction                               -> Gate 2: whoever sets priorities confirms the direction
- [ ] Phase 4  Causes, rules and the target outline
- [ ] Phase 5  The outline sheet and the review call   -> Gate 3: engineers commented, must-haves have owners
- [ ] Phase 6  Issues and build order                  -> Gate 4: a person files, or tells you to
- [ ] Phase 7  Evidence deck and method note
```

## Reference files

| File | Read when |
|---|---|
| [references/audit-json.md](references/audit-json.md) | Before you write to `audit.json` for the first time, and whenever `validate` reports an error you don't understand |
| [references/phase-1-readers-jobs.md](references/phase-1-readers-jobs.md) | `status` says phase 1 |
| [references/phase-2-follow-jobs.md](references/phase-2-follow-jobs.md) | `status` says phase 2 |
| [references/reading-a-page.md](references/reading-a-page.md) | You are about to judge a page, write a finding, or word something people will read |
| [references/agent-reader.md](references/agent-reader.md) | You are checking the set for agents, or the person asks whether the docs are agent-ready |
| [references/sweeps.md](references/sweeps.md) | A page shows a defect a machine could find, you are about to check links, or you need a count for an issue |
| [references/house-rules.md](references/house-rules.md) | The working folder has a `house-rules.md`, or the person corrects how you triage |
| [references/phase-3-direction.md](references/phase-3-direction.md) | `status` says phase 3, or you are about to ask engineers or a manager anything |
| [references/phase-4-causes-rules-outline.md](references/phase-4-causes-rules-outline.md) | `status` says phase 4 |
| [references/phase-5-outline-sheet.md](references/phase-5-outline-sheet.md) | `status` says phase 5, or anyone asks for the sheet |
| [references/phase-6-issues-build-order.md](references/phase-6-issues-build-order.md) | `status` says phase 6 |
| [references/phase-7-evidence-deck.md](references/phase-7-evidence-deck.md) | `status` says phase 7, or anyone asks for the deck |
| [assets/example/](assets/example/README.md) | You want to see a small `audit.json` and what the scripts make of it |

## Scripts

| Command | What it does |
|---|---|
| `audit.py init --product N --dir D` | Creates the working folder and an empty `audit.json` |
| `audit.py inventory --docs PATH [--write]` | Lists the pages of a docs source tree by section, with titles |
| `audit.py validate` | Checks vocabulary, references and the evidence rules. Errors must be fixed |
| `audit.py verify --docs PATH [--branch B]` | Checks that each finding's quote is on its page, at its lines, in a tree checked out on that branch |
| `audit.py status` | Names the open phase, its question and what is missing |
| `audit.py gate N` | Checks phase N's exit condition and its approval. Run it before you say a phase is finished |
| `audit.py count` | Counts stops and jobs by state and by evidence. The only source for numbers |
| `audit.py questions` | Prints the open questions as a numbered round |
| `audit.py sheet --out outline.xlsx [--csv]` | Builds the outline sheet with its five tabs |
| `audit.py render --out DIR` | Writes `jobs.md`, `build-order.md` and `questions.md` |
| `build_deck.py --out evidence.pptx` | Builds the evidence deck from the same data, in its own plain design |
| `agent_surfaces.py URL` | Observes what a published site offers an agent (`llms.txt`, Markdown pages) |
| `markup_checks.py --docs PATH` | Sweeps every page for markup that builds and reads wrongly, and lists every admonition and every sentence that names a reader |
| `link_report.py --docs PATH [--probe]` | Says how many links the project's own check skips, and with `--probe` where each link lands today |
| `troubleshooting_candidates.py --docs PATH` | Lists the failures the guides already describe, as candidates for a troubleshooting page |

The `audit.py` commands and `build_deck.py` take `--file path/to/audit.json`. The three sweep scripts take the docs source folder and read it as text, so they need nothing installed. All need Python 3.9 or later. `sheet` uses `openpyxl` and falls back to CSV. `build_deck.py` needs `python-pptx`. `markup_checks.py` checks YAML blocks only when `PyYAML` is installed, and says so when it isn't.

## Words to use everywhere

- **Reader**: a person, or an agent acting for one, who arrives with a question. **Job**: what they came to finish. **Path**: the pages they would open, in order. **Stop**: one page on the path, or one that should be there.
- **States**: `Works`, `Interrupted` (the page exists and stops the reader), `Missing`, plus `Wrong version`, `Unknown`, `Not applicable`, and `Unchecked` until someone looks.
- **Evidence**: `ran` (someone followed the page and the output is recorded), `read` (checked against the product's source), `unchecked`. An outside address you requested counts as `ran`, with the date, because it can change tomorrow.
- **The test**: copy, run, and it works. A job is finished when the reader ends with something that works and a way to check it. That is the test of a job and of a tutorial. A single how-to or reference page is not marked down for having no final check (see `reading-a-page.md`).
- **Needs**: who can close a finding. `none` (the author can fix it from the page and the source), `fact` (it waits for something only engineering knows), `decision` (someone has to choose).

## Rules that hold in every phase

1. **Look before you ask.** Read what the person pointed at and what it connects to before your first question. Never ask what the repository or their notes already answer.
2. **Evidence only.** The docs source, the product's code, real runs, and the repository's issues and pull requests. Don't fill a gap from memory of the product or from the web. Leave it `Unchecked`.
3. **Facts are yours, decisions are theirs.** Look up every fact you can. Put questions to people in numbered rounds (`audit.py questions`), each saying what waits for it. A decision carries your recommended answer.
4. **Numbers come from a script's output.** Stops, jobs and findings from `audit.py count`. A list or a count in an issue ("12 places in 4 files", "on the newer version only") from the sweep that found it, pasted, with the sweep named. Never count by eye.
5. **No claim before its gate.** Before you tell anyone a phase is finished, run `audit.py gate N` in the same message and quote the result.
6. **You propose, people decide.** Stop at each gate. Record the approval in `approvals` with who and when. A short plan needs the same approval as a long one.
7. **Don't file issues, open pull requests, share the sheet or message anyone unless asked.**

| Claim | It requires | Not enough |
|---|---|---|
| The page works | A `ran` record that ends with the check passing | The commands look right |
| The page is wrong | The page's text quoted, plus the run or the source line that contradicts it | It reads oddly |
| The command fails | A `ran` record with the error as shown | The source disagrees with the page |
| The product requires this | The source or a run on that version, or an engineer's answer | Two pages say so |
| The link works | A request made today that lands on the page the link text names | The link check passed |
| It happens N times | The sweep's output for every page and every version | The pages you happened to read |
| No page covers this | The inventory searched, with the terms you tried | You didn't see one |
| The team agreed | A named person's comment, answer or approval | Nobody objected |
| The phase is finished | `audit.py gate N` printing PASSED | A summary |

Stop and check when you catch yourself writing "should", "probably" or "seems to" about a page, when a count appears in a message and not in `count`'s output, or when you are polishing the deck while the sheet has empty columns.

## Gotchas

- A `Works` that rests on `read` is a prediction. `validate` warns about each one. Say so wherever you report it.
- A finding made on one branch can be wrong on another. Re-read the page on the finding's branch before it becomes an issue, and run `audit.py verify` there. A product limit that holds on one version may be gone on the next: check the fact for that version too, not only the text.
- The sweep scripts read text and don't build the docs. Each hit is a place to look. Open the line before you quote it.
- A sweep's kinds are a starting list. A defect it has no kind for still gets counted across the set, by search, before the finding is written.
- The readers are sketches until someone has been interviewed. Keep `source: sketched` and the line under the cards that invites correction.
- The method assumes the docs tooling is current and the site is at its final address. If not, phase 1 stays open and `status` says why.
- The deck builder lays text out by estimate. Open the deck and look at every slide. Overflow is fixed by shortening the wording in `audit.json`, never by shrinking type.
- The deck builder does not apply an organisation's template. If the team needs one, build the deck first, then move its content onto the template with a slides tool and check every slide again.
- Sources and credits for the mechanics borrowed from other skills are in [CREDITS.md](CREDITS.md).
