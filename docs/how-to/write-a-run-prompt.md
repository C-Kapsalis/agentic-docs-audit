# Write a run prompt for your own docs

The run prompt, `RUN-PROMPT.md`, is the brief every agent session reads first. The template keeps the rules that apply to every audit and leaves blanks for what only you know: the product, the readers, what you suspect, and which pages may be run. This guide fills them in.

## Create the audit folder

From the root of the repository:

```bash
python3 new-audit.py <name> --product "<Product name>" --allow-domain <docs host>
```

For example, for docs published at `docs.example.org` whose upstream project documents itself at `upstream.example.net`:

```bash
python3 new-audit.py lantern --product "Lantern" \
    --allow-domain docs.example.org --allow-domain upstream.example.net
```

The script prints how many `FILL IN` blocks the new `audits/lantern/RUN-PROMPT.md` has. Each one starts with a comment like this:

```markdown
<!-- FILL IN: the product, where its docs source lives and where they're published. -->
```

Fill in the block below the comment, then delete the comment. The supervisor refuses to start while any are left.

If the docs set is close to one in `examples/`, start from that instead with `--example <folder>`, and change what differs.

## Section 4: the product

Give the repository that holds the docs source, the folder inside it, and the published address. The agent clones the repository, works out which branch each published version builds from, and audits the default version in full.

Then answer the questions the method asks up front:

- **Who you are, for records.** The agent writes your name where the method needs a person, for example in `assumptions_confirmed`.
- **Whether the docs tooling is current and the site is at its final address.** The method checks this before auditing pages, because an audit of a site that's about to move goes stale.
- **Who sets priorities.** Give a role, not a name, if the outputs might be shared.
- **Engineering contacts.** If you write "unknown", the agent records engineering questions with no owner instead of guessing one.
- **Hands-on runs.** Say whether the agent may run pages in the sandbox. The agent records your answer as a decision. It isn't an approval of the audit's first gate, which also covers the readers you haven't seen yet.

## Section 5: what you already know

**Notes.** If you have notes about the docs, such as earlier reviews or known problems, put them in the audit's `notes/` folder and list them here. Say that they're leads to check, not evidence. Leave out anything you wouldn't want quoted in a draft issue.

**Readers.** One row per kind of reader, with the question they arrive with, in their words:

```markdown
| Operator, installing | How do I install this on the server I already have? |
```

Keep the two rows the template already has, "Anyone, when it fails" and "Agent reader". Then say which readers matter most: the agent writes their cards first and puts their paths first in every queue.

**Hypotheses.** What you suspect, and where to test it. Write suspicions, not conclusions: the agent has to end each one as a finding, a stop state, a question or a stated limit, and a hypothesis written as a fact invites it to confirm what it was told.

## Section 5b: upstream

If the product packages an upstream project, list the upstream docs and the sections to start from. The agent reads them for words and definitions, never as evidence that a page of your docs works. Add each upstream host with `--allow-domain`, or see {doc}`allow-sites`.

If there's no upstream project, delete section 5b.

## Section 6: which pages get a run

List the pages to run, in order. Put the tutorial first if it builds the state later pages rely on. Then list what isn't approved: pages that need a cloud account, credentials, a GPU, or a system the page doesn't set up itself. Those pages are audited by reading, and the reason goes into the audit's stated limits.

If a tutorial launches its own VM, say so. The agent runs it as written, renamed so its name starts with `audit-`, and deletes it when the run is recorded.

## Check the prompt

From the audit folder, start one session:

```bash
cd audits/<name>
python3 -m venv .venv
MAX_SESSIONS=1 python3 ../../kit/supervise.py
```

If the supervisor stops with `RUN-PROMPT.md isn't ready`, it names what's left. Otherwise, read `PROGRESS.md` after the session: the first log lines show whether the agent understood the product and the readers the way you meant.

## Related

- {doc}`../reference/run-prompt`: every section of the run prompt and what it controls
- {doc}`allow-sites`
