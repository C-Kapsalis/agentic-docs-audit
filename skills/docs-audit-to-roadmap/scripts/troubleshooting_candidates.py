#!/usr/bin/env python3
"""Collect the failures a docs set already describes outside its troubleshooting page.

Usage:
  troubleshooting_candidates.py --docs PATH/TO/docs [--troubleshoot how-to/troubleshoot.rst]
                                [--label "main at 5a6cee3"] [--json out.json] [--md out.md]

A troubleshooting page should list the problems readers really meet. When the
team has no list, the guides hold a first draft: every place where a page says
what can go wrong. This script collects those places from the .rst and .md
sources:

  admonition   A warning, caution, danger, error or attention box, or any other
               box whose text describes a failure.
  sentence     A sentence in running text that describes a failure: "if X
               fails", "may not start", "stuck in", "otherwise".

Each candidate has its page, line, nearest heading, a strength (strong or weak)
and whether a remedy follows: an instruction in the same text, or a code block
right after it. Strong candidates with no remedy are the ones that need an
engineer's answer.

It proposes. A person decides which candidates are problems readers meet, and
nothing here shows that anyone met them. It reads text and does not build the
docs.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from markup_checks import ADMONITIONS, DIRECTIVE, Page, indent_of, pages  # noqa: E402

NEG = (r"fails?|failed|failing|failure|errors?|cannot|can't|unable|stuck|blocked|missing|times? out|timeout|"
       r"crash\w*|denied|refus\w+|incorrect|wrong|lost|unrecoverable|unavailable|broken|"
       r"not (?:work|start|appear|show|available|reachable|ready|valid|found|supported|be \w+)|"
       r"doesn't|does not|don't|do not|isn't|is not|no longer|forgotten|disrupt\w*|pending")
STRONG = [re.compile(r"\bif\b[^.;]{0,180}?\b(?:%s)\b" % NEG, re.I),
          re.compile(r"\bin case\b[^.;]{0,120}?\b(?:%s)\b" % NEG, re.I),
          re.compile(r"\b(?:stuck in|gets? stuck|unrecoverable|data loss|known issue|workaround)\b", re.I)]
WEAK = [re.compile(r"\b(?:may|might|can|could|will)\s+(?:not\b|fail|break|result in|cause|lead to|get stuck|"
                   r"be lost|lose|disrupt)", re.I),
        re.compile(r"\botherwise\b", re.I),
        re.compile(r"\b(?:fails?|failed|failing|failure)\b", re.I),
        re.compile(r"\b(?:an|the|this|following|returns? an?)\s+errors?\b", re.I)]
REMEDY = re.compile(r"\b(?:run|use|set|append|add|check|verify|make sure|ensure|follow|wait|retry|increase|restart|"
                    r"remove|delete|re-?run|refer to|see|upgrade|skip|replace|change|configure|install|uninstall|"
                    r"enable|disable)\b", re.I)
SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z`\"'(])")
BOX_ALWAYS = {"warning", "caution", "danger", "error", "attention"}


def strength_of(text):
    if any(p.search(text) for p in STRONG):
        return "strong"
    if any(p.search(text) for p in WEAK):
        return "weak"
    return None


def scan(pg):
    L = pg.lines
    out = []
    heading = ""
    in_box = set()
    for (i, ind, name, arg) in pg.directives:
        if name not in ADMONITIONS:
            continue
        j = i + 1
        body = [arg] if arg else []
        has_code = False
        while j < len(L) and (not L[j].strip() or indent_of(L[j]) > ind):
            in_box.add(j)
            s = L[j].strip()
            has_code = has_code or bool(pg.code.get(j))
            if s and not s.startswith(":") and not pg.code.get(j) and not s.startswith(".. "):
                body.append(s)
            j += 1
        text = " ".join(" ".join(body).split())
        s = "strong" if name in BOX_ALWAYS else strength_of(text)
        if s:
            out.append({"kind": "admonition", "box": name, "strength": s,
                        "remedy": bool(has_code or REMEDY.search(text)), "line": i + 1, "text": text[:400]})
    # running text, paragraph by paragraph
    para, start = [], 0

    def flush(next_i):
        if not para:
            return
        text = " ".join(" ".join(para).split())
        k = next_i
        while k < len(L) and not L[k].strip():
            k += 1
        code_next = k < len(L) and (bool(DIRECTIVE.match(L[k])) and "code" in L[k] or L[k].lstrip().startswith("```"))
        for sentence in SENT.split(text):
            s = strength_of(sentence)
            if s:
                out.append({"kind": "sentence", "box": "", "strength": s,
                            "remedy": bool(code_next or REMEDY.search(text)), "line": start + 1,
                            "text": sentence[:400]})

    for i, line in enumerate(L):
        s = line.strip()
        under = L[i + 1].strip() if i + 1 < len(L) else ""
        if s and len(under) >= 3 and len(set(under)) == 1 and under[0] in "=-~#*^\"" and not pg.is_md:
            heading = s
        if pg.is_md and s.startswith("#"):
            heading = s.lstrip("# ")
        skip = (not s or pg.code.get(i) or i in in_box or s.startswith((".. ", ":", "|", "#"))
                or (len(set(s)) == 1 and s[0] in "=-~#*^\"+"))
        if skip:
            flush(i)
            para = []
            continue
        if not para:
            start = i
        para.append(s)
        for c in out:
            c.setdefault("heading", heading)
    flush(len(L))
    # headings for admonitions: nearest title above
    titles = []
    for i in range(len(L) - 1):
        u = L[i + 1].strip()
        if L[i].strip() and len(u) >= 3 and len(set(u)) == 1 and u[0] in "=-~#*^\"":
            titles.append((i + 1, L[i].strip()))
        if pg.is_md and L[i].startswith("#"):
            titles.append((i + 1, L[i].lstrip("# ").strip()))
    for c in out:
        above = [t for n, t in titles if n <= c["line"]]
        c["heading"] = above[-1] if above else ""
        c["file"] = pg.rel
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--docs", required=True)
    ap.add_argument("--troubleshoot", default="", help="the troubleshooting page, relative to --docs, if there is one")
    ap.add_argument("--label", default="")
    ap.add_argument("--json")
    ap.add_argument("--md", help="Markdown digest of the strong candidates")
    a = ap.parse_args()
    if not os.path.isdir(a.docs):
        sys.exit(f"No folder at {a.docs}")
    found = []
    for rel, full in pages(a.docs):
        found += scan(Page(rel, full))
    for f in found:
        f["on_troubleshooting_page"] = bool(a.troubleshoot) and f["file"] == a.troubleshoot
    found.sort(key=lambda f: (f["file"], f["line"]))
    outside = [f for f in found if not f["on_troubleshooting_page"]]
    strong = [f for f in outside if f["strength"] == "strong"]
    counts = {"all": len(found), "on_the_troubleshooting_page": len(found) - len(outside), "outside": len(outside),
              "outside_strong": len(strong), "outside_strong_with_no_remedy": sum(1 for f in strong if not f["remedy"]),
              "pages_with_strong_candidates": len({f["file"] for f in strong}),
              "outside_by_kind": dict(Counter(f["kind"] for f in outside))}
    print(a.label or a.docs)
    for k, v in counts.items():
        print(f"  {k:32} {v}")
    print("Candidates only. A person decides which ones readers meet.")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"label": a.label, "docs": os.path.abspath(a.docs), "troubleshooting_page": a.troubleshoot,
                       "counts": counts, "candidates": found}, fh, indent=1, ensure_ascii=False)
    if a.md:
        by_page = defaultdict(list)
        for f in strong:
            by_page[f["file"]].append(f)
        lines = [f"# Troubleshooting candidates: {a.label or a.docs}", "",
                 "Strong candidates only, outside the troubleshooting page. A person decides which are problems "
                 "readers meet.", ""]
        for page in sorted(by_page):
            lines += [f"## `{page}`", ""]
            for f in by_page[page]:
                tag = f["box"] if f["kind"] == "admonition" else "text"
                rem = "" if f["remedy"] else " **(no remedy given)**"
                lines.append(f"- line {f['line']}, {tag}, under \"{f['heading']}\"{rem}: {f['text'][:260]}")
            lines.append("")
        with open(a.md, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))


if __name__ == "__main__":
    main()
