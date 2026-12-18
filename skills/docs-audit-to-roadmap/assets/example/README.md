# Example: a made-up audit

Everything here describes Lantern, an invented self-hosted bookmark service, at the end of phase 2. Every name, page, address and quote is made up. Use it to see the format and to try the scripts.

| File | What it shows |
|---|---|
| `audit.json` | Readers, paths, jobs, six findings and four questions |
| `docs/` | Six small source pages with one case of each thing the sweeps look for |
| `runs/2026-12-13-install.md` | A run record, with the system's own account of where it stopped |
| `house-rules.md` | A team's own triage calls, which the audit reads first |

## The audit file

From the skill's folder:

```bash
F=assets/example/audit.json
python3 scripts/audit.py validate --file $F
python3 scripts/audit.py count --file $F
python3 scripts/audit.py verify --file $F --docs assets/example/docs
python3 scripts/audit.py status --file $F
python3 scripts/audit.py questions --file $F
python3 scripts/audit.py gate 2 --file $F
```

What you should see:

- `validate` passes with two warnings, one for job J3 and one for its stop: the tutorial's `Works` rests on reading the page, not on a run. The method wants that said wherever it's reported.
- `count` reports one of three jobs finished, and five stops: 2 `Works`, 2 `Interrupted`, 1 `Missing`. It also says who can close the six findings: three the author alone, two wait for a fact, one waits for a decision.
- `verify` finds all six quotes at their stated lines.
- `status` says phase 1 is still open, because the example has no agent reader card and nobody approved gate 1. An unattended run stops in this state too: it prepares the gates and passes none.
- `gate 2` passes its exit condition: every stop and job has a state, a reason and evidence.

## The findings, and the rule each one shows

| Finding | Rule |
|---|---|
| F1 | A claim that something fails rests on a run. The error text is from run R1 |
| F2 | The page states a limit ("must be named") that nothing in the source confirms. The finding is a `fact` question, and its change starts with "Confirm" |
| F3 | An issue given as the reason for a step was closed when it was read. Whether the step can go is a `fact` question |
| F4, F5 | A defect a machine can find is counted across the set. `found_by` names the sweep, and the done-test is the same sweep finding nothing |
| F6 | One reader under four names is one finding for the set, and a `decision` |

Try breaking them:

- Change F4's `consequence` to "The command fails when pasted." `validate` warns: the finding rests on a read, and a read can't show a failure.
- Give F1 and F2 the same `issue`. `validate` refuses: one needs nothing and the other waits for a fact, so one change can't close that issue.
- Change a `quote` by a word. `verify` reports it as not found and exits with an error.

## The sweeps

```bash
D=assets/example/docs
python3 scripts/markup_checks.py --docs $D --command-words lanternctl
python3 scripts/link_report.py --docs $D
python3 scripts/troubleshooting_candidates.py --docs $D
```

What you should see:

- `markup_checks.py` reads 6 pages and reports 18 places of 15 kinds: three of `default-role`, two of `image-no-alt` and one of each other kind. It lists 4 admonitions (one directly after another, one directly after a code block, one `tip`) and 4 sentences that name a reader, with four different names. The `yaml-invalid` line needs PyYAML. Without it the script says that YAML was not checked, and the totals drop by one.
- `link_report.py` finds 5 external addresses that start with `http` or `https`. The project's own link check never requests 3 of them, and one ignore pattern is covered by an earlier one. It also finds one address under two link texts, one issue given as the reason for a step, and one address whose scheme is misspelt (`htps`), which a link check would report as unchecked and not as broken. Don't add `--probe` here: the addresses are invented.
- `troubleshooting_candidates.py` finds 3 candidates, 2 of them strong, on the install and backup pages.
