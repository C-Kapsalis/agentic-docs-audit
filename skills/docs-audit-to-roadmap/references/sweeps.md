# Sweeps: check the whole set before you write the finding

Reading finds a defect on the page you happened to open. If a machine could find the same defect, it is almost never on one page. Count it across every page and every published version first. The finding is then about the set, its list is complete on the day it is filed, and nobody has to add "one more page" in a comment.

Three scripts do the counting. All read the docs sources as text and build nothing, so they run anywhere. Each hit is a place to look: open the line before you quote it.

## When to run them

- In phase 1, `markup_checks.py` once, for the sentences that name a reader.
- In phase 2, all three, on every published branch, after the runs and before you write findings from reading.
- Again before filing in phase 6, on the commit the issues will name. Pages move.

```bash
python3 scripts/markup_checks.py --docs <docs> --label "<branch at commit>" --json markup.json --md markup.md
python3 scripts/link_report.py --docs <docs> --label "<branch at commit>" --json links.json --md links.md --probe
python3 scripts/troubleshooting_candidates.py --docs <docs> --troubleshoot <path of the page> --md candidates.md
```

## `markup_checks.py`

| Kind | What the reader gets | Usual fix |
|---|---|---|
| `default-role` | Italic text where code was meant. No formatting at all in a Markdown copy | The inline-code markup of the format in use. Interface labels get the label role, not code |
| `unlinked-target` | The link text in italics with the address printed after it | The missing link syntax, or a cross-reference role for a page of the same set |
| `hand-anchor` | A link in a page's own list of steps that goes nowhere | Link the section by its title |
| `list-in-paragraph` | A list shown as one run-on paragraph with literal bullets | A blank line before the list |
| `block-in-quote` | Commands inside a quote bar. In a Markdown copy the quote breaks at the first empty line | Fix the indentation |
| `comment-directive` | Nothing: the block is read as a comment and never shows | The missing space |
| `curly-quote-in-code` | A command that fails when pasted | Straight quotes |
| `image-no-alt` | A screen reader reads the file address. An agent gets nothing | Alt text that says what the image shows. Someone has to open each image |
| `yaml-invalid`, `yaml-empty-key` | An example that can't be applied, or applies and means something else | Restore the nesting, then check the result against the product. This needs a run or a dry run |
| `output-as-command` | Output with a copy button and shell colours | See second-read's rule on code blocks |
| `data-marked-as-shell` | A manifest or a query coloured as shell | The block's real language |
| `long-code-line` | Part of a command past the visible edge, sometimes the part that matters | Break the line |
| `title-mismatch` | One page under two names | One name, in the navigation and the title |
| `prerelease-pin` | A reader deploying a pre-release without being told | A `fact` question: is the stable one meant? |
| `raw-html` | Depends on the output format | Look at each one |

Two inventories come with it. They don't say what is wrong. They give a person the full list to judge:

- **Admonitions.** Every box with its type, whether it comes directly after another box, and whether it comes directly after a code block. Judge them with second-read's admonition rules. Read boxes that touch as one, and read a box after a command against the command.
- **Sentences that name a reader.** Compare the names. One reader under several names is a finding for the set.

`--command-words` takes the first words of the product's own commands, so its command blocks are not mistaken for output. `--only` keeps some kinds.

## `link_report.py`

Without `--probe` it reads only the sources: what share of the external links the project's own link check never requests (from the ignore list in the Sphinx configuration, if there is one), addresses with a misspelt scheme, one address under several link texts, and links to issues and pull requests with the sentence around them.

With `--probe` it requests every address once and records where it lands. Run it from a machine that may reach those sites, and record the date. Verdicts: `loads`, `redirected`, `lands-elsewhere` (the landing address dropped the page's name, or several addresses now land on one), `broken`, and `not observed` when the request could not be made.

What it can't tell you:

- Whether the landing page is the one the link text names. Open every `lands-elsewhere`, every `one-address-many-labels`, and a sample of `redirected`.
- Whether an issue given as the reason for a step is still a reason. It lists them. You look up the state, write the date, and ask engineering whether the fix is in the version the page documents.
- Whether a link should go to another project at all. For a third-party tool, link the project that maintains it, not a vendor's product built on it.

A redirect that lands on the right page is not a finding. Put it on the list of small fixes that need no decision, because the old address will stop redirecting one day.

## `troubleshooting_candidates.py`

It lists every warning box and every sentence that describes a failure, outside the troubleshooting page, with a strength and whether a remedy follows. Use it three ways: as a first draft of what a troubleshooting page should cover, as a list of questions (the strong candidates with no remedy), and as a check on the admonition work, since most candidates are boxes.

## Writing the finding

- One finding per kind per set, not per page. `page` is the first page in the list; the full list goes in `findings/<kind>.md` or in the issue.
- `found_by` names the script and kind. `quote` is one real line from the list.
- `done_test` is the sweep itself: "`markup_checks.py --only default-role` finds nothing on both branches".
- For two versions, give each version's lines from that version's own run. Don't carry line numbers across.
- A kind the scripts don't have still gets counted: search the set, keep the search terms, and say in the finding how it was counted.
- Don't add a kind to a script to make it catch the one case in front of you. A kind earns its place when it describes a defect any set could have.

## What a sweep is not

It is not a style lint and it doesn't replace reading. It finds what breaks for a reader and can be counted. Whether a page finishes a job is still decided by following the job.
