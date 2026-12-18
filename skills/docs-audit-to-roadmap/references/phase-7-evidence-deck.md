# Phase 7: the evidence deck and the method note

**Open question:** could a colleague repeat this on another set?

## The deck

```bash
python3 scripts/build_deck.py --file <audit.json> --out "Rebuilding the <Product> docs.pptx" --author "<name, role>"
```

The deck comes out in a plain 16:9 design. The builder does not apply an organisation's template. If the team needs its template, build this deck first, then move the content slide by slide onto the template with a slides tool, and run the checks below again on the result.

It builds, in this order, and leaves out any slide whose data is empty:

| Slide | Built from | What it has to do |
|---|---|---|
| Title | `deck.title`, `deck.subtitle`, author, date | |
| How to read this | The first path, stop counts | Teach reader, path and stop with one real path, before any numbers |
| Where each main reader's path stops | `paths` of readers not set aside | One row per reader: the question, the stops coloured by state, where the path ends |
| The readers set aside | `paths` of `set_aside` readers | Show that nothing was thrown away |
| Guidance received, and what it changes | `guidance` | The direction, early, so a reviewer sees their own words |
| The short version | `deck.summary` | Up to five sentences. Write them last |
| The test | counts by evidence | How each claim was checked: `ran`, `read`, `unchecked` |
| The readers | `readers` | The cards, with the line that says they are sketches |
| How many jobs the pages finish | `jobs` | One big number per version |
| Where each job ends | `jobs` by reader | State, one-line reason and evidence label per version |
| Causes | `causes` | Why the pages break |
| Rules | `rules` | Each rule, where today's pages break it, where it comes from |
| What to build, by reader | `outline` | Action and page per reader, must-haves in bold |
| Build order | `build_order` | Each step and the job it finishes |
| The issue plan | `build_order`, `lanes`, `issue_titles` | Every issue on a step, in parallel or parked |
| Open questions | `questions` without an answer | What waits for each |
| Decisions made | `decisions` | Outcome and what it unblocks |
| What this plan can't claim | `limits` | |

`deck.summary` is yours to write: the readers, the job counts from `audit.py count`, the one fact about the product that reframes the plan, and the proposal in a sentence.

### Check it before anyone sees it

The builder lays text out by estimate. Open the deck and look at every slide.

- Text that overflows a box or a table that runs off the slide: shorten the wording in `audit.json` and rebuild. Don't shrink the type.
- Every number matches `audit.py count`.
- No slide says a page works on the strength of a `read` without the label next to it.
- The deck is a pre-read for people who want the evidence. For the meeting itself, present the sheet.

## The method note

Write `method-and-limits.md` in the working folder:

1. **The result**, as a table: what exists now and where (the sheet, the issues, the deck, the patches).
2. **The steps you took**, in order, with what each one produced.
3. **What went wrong and how it was caught.** A wrong assumption about versions, a finding carried to the wrong branch, work listed as finishable alone that needed a reviewer.
4. **Limits**, from `limits[]`. They always say whose experience the reader evidence comes from, what was `ran` and what was only `read`, what is still `Unchecked`, what was tried locally and not in the real pipeline, which sweeps ran on which versions, and the date the links were requested.
5. **What to remove before a public version**: ticket numbers, colleagues' names, internal documents.

If all reader evidence comes from one person, propose two small tests and say what result would change the plan:

- **Can someone else finish it?** One or two people who haven't used the product follow the entry path until the product does something. Record where each stops, and the words they use for the machine they work on.
- **Where would you look?** A card sort of the how-to titles, the proposed ones included. See whether the groups in the outline appear unprompted.

## Exit

```bash
python3 scripts/audit.py gate 7 --file <audit.json>
```

A colleague who wasn't involved should be able to read the method note, open `audit.json`, and repeat the audit on another set.
