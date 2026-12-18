# House rules: a team's own triage calls

The rules in this skill are defaults. A team that has run an audit ends up with calls of its own: things it decided are not findings for its readers, conventions its platform needs, a vocabulary. Those go in a file called `house-rules.md` in the working folder, beside `audit.json`. This page describes that file. The skill doesn't ship one, apart from a made-up one in `assets/example/`.

## How it is used

- If the working folder has a `house-rules.md`, read it at the start of every session, before `reading-a-page.md`.
- Where it disagrees with a default in this skill, it wins. Where it disagrees with the project's own published style guide, the style guide wins and you say so.
- It never loosens an evidence rule. No house rule turns a `read` into a `ran`, or a guess into a finding.
- When the person corrects a triage call twice in the same way, offer to add it. Write the rule in their words, with the date and one made-up or real example, and ask before saving.

## What belongs in it

One rule per entry: the rule, what it applies to, and why.

```markdown
## Not findings

- A placeholder in a how-to guide. Our readers are administrators and know what one is. (2026-01-15)

## Always findings

- A package install with no index refresh before it. On this platform a stale index fails the install on a fresh machine. Applies to every page with an install command. (2026-01-15)

## Names

- The person who deploys and runs the product is "the operator" on every page.

## Links

- For a third-party tool, link the upstream project's own documentation.
```

A platform convention, such as the second entry above, is a house rule even when it feels universal. It is true for one packaging system and noise for another.

## What does not belong in it

- Findings. They go in `audit.json`.
- Rules about how a page is written that would hold for any docs set. Propose those for `second-read-editor`.
- Anything that names a colleague or quotes an internal document, if the working folder may be shared.
