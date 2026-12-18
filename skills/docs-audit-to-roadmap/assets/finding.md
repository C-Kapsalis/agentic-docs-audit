# <Page title>: <the change, in a few words>

- **Finding id:**
- **Page and lines:** `path/to/page`, lines
- **Branch and commit read:**
- **Evidence:** ran (run record: ...) / read (source file and line: ...). On a read, say what the source shows. Don't say the command fails.
- **Found by:** reading / a sweep (script and kind, and the commit it ran on)
- **Needs:** none, the author can close it / fact, it waits for an answer only engineering has / decision, someone has to choose
- **Required or optional:** required, a checkable error / optional, style or flow

## What the page says

> exact text, copied

For a finding from a sweep: one real line here, then the sweep's full list, pasted, one row per place, with each version's own line numbers. The count is the length of the list.

## What happens to the reader

One or two sentences, in the order they would meet it.

## Proposed change

The smallest edit that fixes it. Give the new wording or the corrected command only if a run or the source supports it. Otherwise say what has to be found out, and who can answer.

If the finding rests on something the page states about the product (a required name, a limit, a workaround), and you have not seen it in the source or a run for this version, start with "Confirm that ..., then ...". Its `needs` is `fact`.

## Waits for

A question (id), another issue, or nothing. Work in another repository and anything another team has to supply are issues of their own, linked here.

## One change can close this

Yes: one person, one repository, no answer outstanding. If not, say what has to be split off before this is filed.

## Done when

How anyone can check the fix, in one or two lines. For a procedure: the last step, and how the reader can tell it worked. For a finding from a sweep: the same sweep finds nothing.

## Triage

- **First:** P1 stops a reader / P2 slows or misleads / P3 structural
- **Second:** where the page sits in the target outline, how many pages wait for it, whether it outlives the current version
