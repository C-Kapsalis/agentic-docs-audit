# The agent reader

A coding agent or an answer engine fetches the docs for someone. It arrives at one page with no history, usually reads Markdown or plain text, can't see screenshots, and acts on what the page says. Give it a reader card (`kind: agent`) and a path like every other reader.

## Order of work: finding comes before reading

Agents cope with the text of a page. They fail at **navigation**: guessing addresses, getting 404s, never learning that a Markdown version or an index exists. So check and fix in this order, and stop adding items lower down until the ones above work.

| # | Stop on the agent's path | How to check | Evidence |
|---|---|---|---|
| 1 | An index for agents at the docs address (`llms.txt`) | `python3 scripts/agent_surfaces.py <docs URL>` | `ran` |
| 2 | The index describes **this** set: right product, right version, links that resolve | Read the index against the inventory | `read` |
| 3 | The index links to Markdown or plain-text pages, not HTML | Same script | `ran` |
| 4 | Each page has a Markdown version, and that version links back to the index near its top | Same script, on a sample | `ran` |
| 5 | The page says in its title or first heading which question or task it answers | Read the source | `read` |
| 6 | The page names the product version it applies to, and its prerequisites | Read the source | `read` |
| 7 | Each section can be understood alone: subject named, no "as above", terms defined or linked at first use | Read the source | `read` |
| 8 | Commands are complete and copyable, with the expected output shown | Read the source, or a run | `read` or `ran` |
| 9 | Nothing is carried only by an image | `python3 scripts/markup_checks.py --docs <docs>`: `image-no-alt`, for the whole set | `read` |

Where the organisation has its own guidance for search engines and AI answers, use that list for items 5 to 9.

Several kinds from `markup_checks.py` matter more to an agent than to a person, because a Markdown copy of the page drops what the HTML still hints at: text in the default role loses all formatting, an output block can't be told from a command, a block quote around code breaks at the first empty line. Count them for the set (`sweeps.md`) and link the findings from the agent's path.

## Running the script

```bash
python3 scripts/agent_surfaces.py https://docs.example.com/product/ --sample 8 --json agent-surfaces.json
```

It makes plain GET requests, so run it only against a site you may fetch, from a machine that can reach it. Each line is one observation with its status code. "Not observed" means the request failed. It is not a pass and not a failure. Record the date with the result, because a site changes.

If the site can't be reached from where you are, give the person the command and ask for the output. Don't guess from the source tree whether the published site has an index: the tooling may generate one at build time.

## Writing it down

- Put the agent's stops in its path, with the state from the table: `Works`, `Interrupted` (it exists and is wrong, for example an index that describes another product) or `Missing`.
- Items 1 to 4 are usually one finding against the docs tooling or its configuration. Items 5 to 9 are per page, and most are already findings for human readers. Link them; don't duplicate them.
- In the outline, agent work is rarely a new page. It is a rule for every page (phase 4) and a row in the questions tab for whoever owns the tooling.

## Don't

- Don't chase a score. A missing feature the product doesn't have is not a failure.
- Don't claim "agent-ready" from the source alone. Items 1 to 4 need an observation of the published site.
