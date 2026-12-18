# new-audit.py

Creates the folder for one audit under `audits/`. It uses the Python standard library only.

## Usage

```text
python3 new-audit.py <name> --product "<Product name>" [--example <example>]
                     [--allow-domain <host>]...
```

## Arguments

| Argument | Required | Meaning |
|---|---|---|
| `<name>` | Yes | The folder name under `audits/`. Lowercase letters, digits and hyphens, starting with a letter or digit. It's also the name of the folder inside the audit that holds `audit.json` |
| `--product` | Yes | The product's name, as its docs write it. Fills `{{PRODUCT}}` in the run prompt |
| `--example` | No | Start from `examples/<example>/RUN-PROMPT.md` and its `domains.txt` instead of the blank template |
| `--allow-domain` | No | A host the agent may fetch pages from. Repeat for each host. `*.example.com` allows every subdomain |

## Environment variables

| Variable | Default | Effect |
|---|---|---|
| `PRIMARY_MODEL` | `meta/muse-ember-1.1:free` | The model written into the audit's `opencode.jsonc` as its default and context-limit entry |

## What it creates

```text
audits/<name>/
├── RUN-PROMPT.md     the run prompt, with {{PRODUCT}}, {{SLUG}} and {{SKILL_DIR}} filled in
├── opencode.jsonc    OpenCode permissions for this audit
├── notes/            empty, for your notes
└── logs/             empty, for the supervisor
```

In `opencode.jsonc`, the script fills in:

- the folder the agent may write to: the audit's absolute path
- the hosts the agent may fetch from: `github.com` and `raw.githubusercontent.com`, then the example's hosts, then each `--allow-domain`, in that order and without duplicates
- the default model

`{{SKILL_DIR}}` becomes the absolute path of `skills/docs-audit-to-roadmap` in this repository, so the run prompt keeps working if you start the supervisor from elsewhere. If you move the repository, create the audit again or edit the paths.

## Errors

| Message | Cause |
|---|---|
| `Use lowercase letters, digits and hyphens for the name.` | `<name>` has other characters |
| `audits/<name> already exists.` | The script never overwrites an audit. Pick another name, or remove the folder yourself |
| `No example called '<example>' in examples/.` | There's no `examples/<example>/RUN-PROMPT.md` |
| `These don't look like host names: [...]` | A host has a scheme, a path or a port. Give the host only |
