#!/usr/bin/env python3
"""Sweep a docs source tree for markup that builds without a warning and reads wrongly.

Usage:
  markup_checks.py --docs PATH/TO/docs [--label "main at 5a6cee3"]
                   [--json out.json] [--md out.md] [--only KIND,KIND]
                   [--max-code-width 100] [--command-words "mytool,othertool"]

One finding on one page is a reason to run this on every page and every
version before the finding is written. It reads the .rst and .md sources as
text. It does not build the docs, so it needs nothing installed, and it can be
wrong where the markup is unusual: open the line before you quote it.

What it reports, by kind:

  default-role        `text` in single backticks in reStructuredText. It renders
                      as italics, and as plain text in a Markdown copy.
  unlinked-target     `label <address>` with no trailing underscore: not a link.
  hand-anchor         `label <#anchor>`_ : a hand-typed in-page anchor. The
                      section with that title loses its id, so the link lands
                      nowhere.
  list-in-paragraph   A list with no blank line before it. It joins the paragraph.
  block-in-quote      A directive indented under ordinary text. It lands in a
                      block quote.
  comment-directive   ".. name::text" with no space after the colons. It is read
                      as a comment, so its content never shows.
  curly-quote-in-code Typographic quotes inside a code block.
  image-no-alt        An image or figure with no alt text.
  yaml-invalid        A YAML block that does not parse (needs PyYAML).
  yaml-empty-key      A YAML block that parses with a key left empty and its
                      children beside it: usually lost indentation.
  output-as-command   A block with no line that looks like a command, after a
                      sentence that announces output.
  data-marked-as-shell  A block marked as shell whose content is a manifest, a
                      query or JSON.
  long-code-line      A line in a command block longer than --max-code-width:
                      part of it may sit past the visible edge.
  title-mismatch      A navigation entry that rewords the page title (one that
                      only shortens it is left alone).
  prerelease-pin      A command that names a pre-release channel or tag.
  raw-html            A raw HTML block.

It also writes two inventories that need a person's judgment:

  admonitions         Every admonition with its type, whether another admonition
                      comes directly before it, and whether a code block does.
  reader-names        Every sentence that says who a page is for.

Counts in an issue come from this output. Don't count by eye.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, OrderedDict

try:
    import yaml  # optional
except Exception:  # pragma: no cover
    yaml = None

CODE_DIRECTIVES = {"code-block", "code", "sourcecode", "parsed-literal", "terminal", "literalinclude", "raw", "math"}
SHELL_LANGS = {"bash", "sh", "shell", "console", "shell-session", "zsh", "text", "none", ""}
DATA_LANGS = {"yaml", "yml", "json", "python", "py", "ini", "toml", "hcl", "terraform", "rst", "dockerfile",
              "diff", "xml", "html", "css", "javascript", "js", "go", "rust", "sql", "promql"}
ADMONITIONS = {"note", "important", "caution", "warning", "danger", "error", "tip", "hint", "attention",
               "admonition", "seealso"}
DIRECTIVE = re.compile(r"^(\s*)\.\. ([A-Za-z][\w:+-]*)::(?:\s+(.*))?$")
BAD_DIRECTIVE = re.compile(r"^\s*\.\. ([A-Za-z][\w+-]*)::\S")
LIST_ITEM = re.compile(r"^(\s*)(?:[*+\-]|\d+[.)]|#\.|\([\da-z]+\))\s+\S")
CURLY = re.compile("[\u201c\u201d\u2018\u2019]")
DEFAULT_ROLE = re.compile(r"(?<![`:\w\\])`(?!`)([^`\n]+?)`(?![`_\w])")
ROLE_BEFORE = re.compile(r":[\w.+-]+:$")
TARGET_LIKE = re.compile(r"^(.+?)\s*<([^<>]+)>$")
HAND_ANCHOR = re.compile(r"`([^`<]+?)\s*<#([^<>]+)>`__?")
CUE = re.compile(
    r"\b(output|returns?|returned|should (show|see|look|be|display|print|list|read|report)"
    r"|you (should |will |can )?(get|see)|expected|looks? like|similar to|response|prints?"
    r"|is (shown|displayed|listed)|shows?:|result)\b", re.I)
COMMAND_WORDS = ("sudo apt apt-get pip pip3 python python3 git curl wget export cat echo cd mkdir chmod cp mv rm ls grep "
                 "sed awk jq yq tar make docker podman kubectl helm terraform ssh scp source watch openssl npm npx "
                 "cargo go snap brew dnf yum systemctl until for while if").split()
READER = re.compile(r"\b(intended (?:only )?for|(?:guide|page|tutorial|content|section|documentation) is for|"
                    r"(?:guides|pages|tutorials) are for|aimed at|written for|(?:the|its|target) audience)\b", re.I)
PRERELEASE = re.compile(r"\b(channel|risk|track|tag|version|image|revision)\b[^\n]{0,40}?[=/: \"'](edge|beta|candidate|"
                        r"nightly|alpha|rc\d*|latest/edge)\b", re.I)
SKIP_DIRS = ("_build", "node_modules")


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def pages(docs):
    for root, dirs, files in os.walk(docs):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x not in SKIP_DIRS and "venv" not in x)
        for name in sorted(files):
            if name.endswith((".rst", ".md")):
                full = os.path.join(root, name)
                yield os.path.relpath(full, docs).replace(os.sep, "/"), full


def page_title(lines, is_md):
    if is_md:
        for l in lines[:60]:
            if l.startswith("# "):
                return l[2:].strip()
        return ""
    for i in range(min(len(lines) - 1, 60)):
        under = lines[i + 1].strip()
        text = lines[i].strip()
        if text and len(under) >= 3 and len(set(under)) == 1 and under[0] in "=-~#*^\"" \
                and not (len(set(text)) == 1 and text[0] in "=-~#*^\""):
            return text
    return ""


def plain(text):
    """Strip inline markup so two spellings of one title compare equal."""
    text = re.sub(r":[\w.+-]+:`([^`<]+?)(?:\s*<[^>]+>)?`", r"\1", text)
    text = re.sub(r"`+([^`]+?)`+_*", r"\1", text)
    return re.sub(r"\s+", " ", text.replace("*", "")).strip()


class Page:
    """One source file, split into prose lines and code blocks."""

    def __init__(self, rel, full):
        self.rel = rel
        self.is_md = rel.endswith(".md")
        with open(full, encoding="utf-8", errors="replace") as fh:
            self.lines = fh.read().splitlines()
        self.code = {}        # line index -> True for lines inside a code block
        self.blocks = []      # dicts: start (1-based), lang, options, body [(lineno, text)], lead, indent, kind
        self.directives = []  # (index, indent, name, argument)
        (self._scan_md if self.is_md else self._scan_rst)()

    def _lead(self, i):
        k = i - 1
        while k >= 0 and not self.lines[k].strip():
            k -= 1
        return (self.lines[k].strip(), k) if k >= 0 else ("", -1)

    def _scan_rst(self):
        L = self.lines
        i = 0
        while i < len(L):
            line = L[i]
            m = DIRECTIVE.match(line)
            literal = (not m and line.rstrip().endswith("::") and not line.lstrip().startswith("..")
                       and i + 1 < len(L) and not L[i + 1].strip())
            if not m and not literal:
                i += 1
                continue
            ind = indent_of(line)
            name = m.group(2).lower() if m else "::"
            arg = (m.group(3) or "").strip() if m else ""
            if m:
                self.directives.append((i, ind, name, arg))
            if not (literal or name in CODE_DIRECTIVES):
                i += 1
                continue
            j = i + 1
            options = []
            while m and j < len(L) and L[j].strip().startswith(":") and indent_of(L[j]) > ind:
                options.append(L[j].strip())
                j += 1
            body = []
            while j < len(L) and (not L[j].strip() or indent_of(L[j]) > ind):
                if L[j].strip():
                    body.append((j + 1, L[j]))
                self.code[j] = True
                j += 1
            lead, _ = self._lead(i)
            self.blocks.append({"start": i + 1, "lang": arg.lower() if name != "raw" else "raw:" + arg.lower(),
                                "options": options, "body": body, "lead": lead if m else line.strip(),
                                "indent": ind, "kind": name})
            i = j

    def _scan_md(self):
        L = self.lines
        i = 0
        while i < len(L):
            m = re.match(r"^(\s*)(`{3,}|~{3,})\s*\{?([\w+-]*)\}?(.*)$", L[i])
            if not m:
                i += 1
                continue
            fence, lang, rest = m.group(2), m.group(3).lower(), m.group(4).strip()
            j = i + 1
            body = []
            while j < len(L) and not L[j].strip().startswith(fence[0] * len(fence)):
                if L[j].strip():
                    body.append((j + 1, L[j]))
                self.code[j] = True
                j += 1
            lead, _ = self._lead(i)
            if lang in ADMONITIONS:  # MyST admonition fence: prose, not code
                for k in range(i + 1, j):
                    self.code.pop(k, None)
                self.directives.append((i, indent_of(L[i]), lang, rest))
            else:
                kind = lang if lang in CODE_DIRECTIVES else "fence"
                real = rest.split()[0].lower() if lang in CODE_DIRECTIVES and rest else lang
                options = [b[1].strip() for b in body if b[1].strip().startswith(":")]
                body = [b for b in body if not b[1].strip().startswith(":")]
                self.blocks.append({"start": i + 1, "lang": real, "options": options, "body": body,
                                    "lead": lead, "indent": indent_of(L[i]), "kind": kind})
            i = j + 1


def looks_like_command(text, words):
    t = text.strip()
    if t.startswith(("$ ", "# ", "./", "~/", "!")) or "<<" in t or t.endswith("\\"):
        return True
    first = t.split(" ", 1)[0]
    return first in words or bool(re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t))


def yaml_empty_keys(doc, trail=""):
    """Keys with no value whose next sibling looks like it was meant to be their child."""
    out = []
    if isinstance(doc, dict):
        keys = list(doc)
        for n, k in enumerate(keys):
            here = f"{trail}.{k}" if trail else str(k)
            if doc[k] is None and n + 1 < len(keys) and str(k) in (
                    "metadata", "spec", "template", "selector", "data", "rules", "subjects", "roleRef",
                    "containers", "predictor", "model", "resources", "env", "volumes", "labels", "annotations",
                    "nodeSelector", "tolerations", "affinity", "securityContext", "ports", "stringData"):
                out.append(here)
            out += yaml_empty_keys(doc[k], here)
    elif isinstance(doc, list):
        for n, item in enumerate(doc):
            out += yaml_empty_keys(item, f"{trail}[{n}]")
    return out


def check_page(pg, a, titles, found, admon, readers):
    L = pg.lines
    words = set(COMMAND_WORDS) | set(a.command_words)

    def add(kind, lineno, text, **extra):
        found.append(dict(kind=kind, file=pg.rel, line=lineno, text=" ".join(str(text).split())[:180], **extra))

    # ---- line by line, outside code
    for i, line in enumerate(L):
        if pg.code.get(i):
            continue
        if not pg.is_md:
            m = BAD_DIRECTIVE.match(line)
            if m:
                add("comment-directive", i + 1, line.strip())
            for m in HAND_ANCHOR.finditer(line):
                add("hand-anchor", i + 1, m.group(0))
            if not DIRECTIVE.match(line) and not line.lstrip().startswith(".. "):
                # blank out what is correctly marked up, so only stray single backticks remain
                rest = re.sub(r"``.*?``", lambda m: " " * len(m.group(0)), line)
                rest = re.sub(r":[\w.+-]+:`[^`]*`", lambda m: " " * len(m.group(0)), rest)
                rest = re.sub(r"`[^`]*`__?(?!\w)", lambda m: " " * len(m.group(0)), rest)
                for m in DEFAULT_ROLE.finditer(rest):
                    inner = m.group(1)
                    t = TARGET_LIKE.match(inner)
                    if t and "<" not in t.group(1) and re.match(r"(https?://\S+|[\w./-]+)$", t.group(2)):
                        add("unlinked-target", i + 1, m.group(0))
                    elif not (t and t.group(2).startswith("#")):
                        add("default-role", i + 1, inner)
            # a list glued to the paragraph above it
            li = LIST_ITEM.match(line)
            if li and i > 0 and L[i - 1].strip() and not pg.code.get(i - 1):
                prev = L[i - 1]
                if (not LIST_ITEM.match(prev) and indent_of(prev) == indent_of(line)
                        and not prev.lstrip().startswith((".. ", ":", "|"))
                        and not re.match(r"^\s*([=\-~#*^\"+`])\1{2,}\s*$", prev)
                        and not re.match(r"^\s*([=\-~#*^\"+`])\1{2,}\s*$", line)
                        and not any(indent_of(L[k]) < indent_of(line) and LIST_ITEM.match(L[k])
                                    for k in range(max(0, i - 6), i) if L[k].strip())):
                    add("list-in-paragraph", i + 1, prev.strip()[-60:] + " / " + line.strip()[:60])
        if READER.search(line) and not line.lstrip().startswith((".. _", "#")):
            readers.append({"file": pg.rel, "line": i + 1, "text": " ".join(line.split())[:200]})

    # ---- directives
    if not pg.is_md:
        for (i, ind, name, arg) in pg.directives:
            if name in ("image", "figure"):
                j = i + 1
                has_alt = False
                while j < len(L) and (not L[j].strip() or indent_of(L[j]) > ind):
                    if L[j].strip().startswith(":alt:") and L[j].split(":alt:", 1)[1].strip():
                        has_alt = True
                    if L[j].strip() and not L[j].strip().startswith(":"):
                        break
                    j += 1
                if not has_alt:
                    add("image-no-alt", i + 1, arg)
            if ind > 0 and name not in ("image", "figure") or (ind > 0 and name in CODE_DIRECTIVES):
                k = i - 1
                while k >= 0 and not L[k].strip():
                    k -= 1
                if k >= 0 and not pg.code.get(k):
                    prev = L[k]
                    pind = indent_of(prev)
                    item = LIST_ITEM.match(prev)
                    under_item = False
                    for q in range(k, max(-1, k - 80), -1):   # nearest line that owns this indentation
                        if not L[q].strip() or pg.code.get(q):
                            continue
                        qi = indent_of(L[q])
                        if qi < ind:
                            it = LIST_ITEM.match(L[q])
                            content_col = len(re.match(r"^\s*(?:[*+\-]|\d+[.)]|#\.|\([\da-z]+\))\s+", L[q]).group(0)) if it else None
                            under_item = bool(it and content_col == ind) or bool(DIRECTIVE.match(L[q])) \
                                or L[q].lstrip().startswith((":", ".. ")) or L[q].rstrip().endswith("::")
                            owner_is_text = not under_item
                            break
                    else:
                        owner_is_text = False
                    if pind < ind and not item and owner_is_text and name in CODE_DIRECTIVES:
                        add("block-in-quote", i + 1, f".. {name}:: {arg}")
            if name == "raw" and "html" in arg.lower():
                add("raw-html", i + 1, arg)
            if name in ADMONITIONS:
                k = i - 1
                while k >= 0 and not L[k].strip():
                    k -= 1
                # what ends directly above this box?
                back_to_back = False
                after_code = bool(pg.code.get(k)) if k >= 0 else False
                for (pi, pind_, pname, _parg) in pg.directives:
                    if pi < i and pname in ADMONITIONS and pind_ == ind:
                        end = pi + 1
                        while end < len(L) and (not L[end].strip() or indent_of(L[end]) > pind_):
                            end += 1
                        if end == i or not any(L[x].strip() for x in range(end, i)):
                            back_to_back = True
                j = i + 1
                body = [arg] if arg else []
                options = []
                while j < len(L) and (not L[j].strip() or indent_of(L[j]) > ind):
                    s = L[j].strip()
                    if s.startswith(":") and not body:
                        options.append(s)
                    elif s:
                        body.append(s)
                    j += 1
                admon.append({"file": pg.rel, "line": i + 1, "type": name, "back_to_back": back_to_back,
                              "after_code": after_code, "options": options,
                              "text": " ".join(" ".join(body).split())[:240]})
    else:
        for (i, ind, name, arg) in pg.directives:
            if name in ADMONITIONS:
                admon.append({"file": pg.rel, "line": i + 1, "type": name, "back_to_back": False,
                              "after_code": False, "options": [], "text": arg[:240]})
        for i, line in enumerate(L):
            if not pg.code.get(i):
                for m in re.finditer(r"!\[\s*\]\(([^)]+)\)", line):
                    add("image-no-alt", i + 1, m.group(1))

    # ---- code blocks
    for b in pg.blocks:
        if not b["body"]:
            continue
        lang = b["lang"]
        text = "\n".join(t for _, t in b["body"])
        if b["kind"] == "raw" or lang.startswith("raw:"):
            continue
        for n, t in b["body"]:
            if CURLY.search(t):
                add("curly-quote-in-code", n, t.strip())
        if lang in ("yaml", "yml") and yaml is not None:
            base = min(indent_of(t) for _, t in b["body"])
            src = "\n".join(t[base:] for _, t in b["body"])
            if "{{" not in src and "<" not in src.split("\n")[0]:
                try:
                    docs_ = list(yaml.safe_load_all(src))
                    empty = [k for d_ in docs_ for k in yaml_empty_keys(d_)]
                    if empty:
                        add("yaml-empty-key", b["start"], ", ".join(empty[:6]))
                except yaml.YAMLError as exc:
                    mark = getattr(exc, "problem_mark", None)
                    add("yaml-invalid", b["start"] if not mark else b["body"][min(mark.line, len(b["body"]) - 1)][0],
                        (getattr(exc, "problem", "") or str(exc)).strip())
        runnable = any(looks_like_command(t, words) for _, t in b["body"])
        lead_plain = re.sub(r"``[^`]*``|`[^`]*`_*", " ", b["lead"])
        cue = bool(CUE.search(lead_plain)) and b["lead"].rstrip().endswith((":", ".", "::"))
        marked_done = any("no-copy" in o or "nocopy" in o for o in b["options"])
        if not marked_done and lang not in DATA_LANGS and b["kind"] != "literalinclude":
            if cue and not runnable:
                add("output-as-command", b["start"], b["body"][0][1].strip(), marked=lang or "(none)",
                    sign="the sentence before announces output, and no line looks like a command")
            elif (not runnable and lang in SHELL_LANGS - {"text", "none", ""}
                  and re.match(r"^\s*(\{|\[|\"|- |---|[\w.\"/-]+:(\s|$))", b["body"][0][1])):
                add("data-marked-as-shell", b["start"], b["body"][0][1].strip(), marked=lang)
        if lang in SHELL_LANGS - {"text", "none"} and runnable:
            for n, t in b["body"]:
                width = len(t) - b["indent"] - 3
                if width > a.max_code_width and not t.rstrip().endswith("\\"):
                    add("long-code-line", n, t.strip()[:120], width=width)
                    break
            for n, t in b["body"]:
                m = PRERELEASE.search(t)
                if m and not t.lstrip().startswith("#"):
                    add("prerelease-pin", n, t.strip())

    # ---- navigation entries against page titles
    if not pg.is_md:
        for (i, ind, name, arg) in pg.directives:
            if name != "toctree":
                continue
            j = i + 1
            while j < len(L) and (not L[j].strip() or indent_of(L[j]) > ind):
                m = re.match(r"^\s+(.+?)\s*<([^<>]+)>\s*$", L[j])
                if m and not m.group(2).startswith(("http", "self")):
                    target = os.path.normpath(os.path.join(os.path.dirname(pg.rel), m.group(2).lstrip("/")))
                    if m.group(2).startswith("/"):
                        target = m.group(2).lstrip("/")
                    target = target.replace(os.sep, "/")
                    for cand in (target + ".rst", target + ".md", target + "/index.rst", target + "/index.md"):
                        if cand in titles:
                            # a navigation entry that shortens the title is normal; one that rewords it is not
                            if titles[cand] and plain(m.group(1)).lower() not in plain(titles[cand]).lower():
                                add("title-mismatch", j + 1, f'navigation "{m.group(1)}" / page title "{titles[cand]}"',
                                    target=cand)
                            break
                j += 1


KINDS = ["default-role", "unlinked-target", "hand-anchor", "list-in-paragraph", "block-in-quote",
         "comment-directive", "curly-quote-in-code", "image-no-alt", "yaml-invalid", "yaml-empty-key",
         "output-as-command", "data-marked-as-shell", "long-code-line", "title-mismatch", "prerelease-pin", "raw-html"]


def run(a):
    all_pages = [Page(rel, full) for rel, full in pages(a.docs)]
    titles = {pg.rel: page_title(pg.lines, pg.is_md) for pg in all_pages}
    found, admon, readers = [], [], []
    for pg in all_pages:
        check_page(pg, a, titles, found, admon, readers)
    if a.only:
        found = [f for f in found if f["kind"] in a.only]
    found.sort(key=lambda f: (KINDS.index(f["kind"]), f["file"], f["line"]))
    counts = OrderedDict()
    for k in KINDS:
        items = [f for f in found if f["kind"] == k]
        if items:
            counts[k] = {"places": len(items), "files": len({f["file"] for f in items})}
    types = Counter(x["type"] for x in admon)
    return {"label": a.label, "docs": os.path.abspath(a.docs), "pages": len(all_pages),
            "yaml_checked": yaml is not None, "counts": counts, "findings": found,
            "admonitions": {"total": len(admon), "by_type": dict(types),
                            "back_to_back": sum(1 for x in admon if x["back_to_back"]),
                            "after_code": sum(1 for x in admon if x["after_code"]), "items": admon},
            "reader_names": readers}


def to_md(res):
    out = [f"# Markup sweep: {res['label'] or res['docs']}", "",
           f"{res['pages']} pages read as text. Open each line before you quote it.", ""]
    if not res["yaml_checked"]:
        out += ["YAML blocks were not checked: PyYAML is not installed.", ""]
    out += ["| Kind | Places | Files |", "|---|---|---|"]
    out += [f"| {k} | {v['places']} | {v['files']} |" for k, v in res["counts"].items()] + [""]
    for k in res["counts"]:
        out += [f"## {k}", "", "| File | Line | Text |", "|---|---|---|"]
        out += [f"| `{f['file']}` | {f['line']} | {f['text'].replace('|', '/')} |"
                for f in res["findings"] if f["kind"] == k] + [""]
    ad = res["admonitions"]
    out += ["## Admonitions (for a person to judge)", "",
            f"{ad['total']} in all: " + ", ".join(f"{n} {t}" for t, n in sorted(ad["by_type"].items())) + ". "
            f"{ad['back_to_back']} come directly after another admonition, {ad['after_code']} directly after a code block.",
            "", "| File | Line | Type | After another | After code | Text |", "|---|---|---|---|---|---|"]
    out += [f"| `{x['file']}` | {x['line']} | {x['type']} | {'yes' if x['back_to_back'] else ''} | "
            f"{'yes' if x['after_code'] else ''} | {x['text'][:110].replace('|', '/')} |" for x in ad["items"]] + [""]
    out += ["## Sentences that name a reader", "", "| File | Line | Text |", "|---|---|---|"]
    out += [f"| `{x['file']}` | {x['line']} | {x['text'][:140].replace('|', '/')} |" for x in res["reader_names"]] + [""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--docs", required=True, help="the docs source folder")
    ap.add_argument("--label", default="", help='for example "main at 5a6cee3"')
    ap.add_argument("--json", help="write everything as JSON")
    ap.add_argument("--md", help="write a Markdown digest with tables that can be pasted")
    ap.add_argument("--only", default="", help="comma-separated kinds to keep")
    ap.add_argument("--max-code-width", type=int, default=100)
    ap.add_argument("--command-words", default="",
                    help="comma-separated first words of commands in this product, beyond the common ones")
    a = ap.parse_args()
    a.only = [k.strip() for k in a.only.split(",") if k.strip()]
    a.command_words = [w.strip() for w in a.command_words.split(",") if w.strip()]
    if not os.path.isdir(a.docs):
        sys.exit(f"No folder at {a.docs}")
    res = run(a)
    print(f"{res['label'] or res['docs']}: {res['pages']} pages")
    for k, v in res["counts"].items():
        print(f"  {k:21} {v['places']:4} in {v['files']} file(s)")
    if not res["counts"]:
        print("  nothing found")
    if not res["yaml_checked"]:
        print("  YAML blocks not checked: PyYAML is not installed")
    ad = res["admonitions"]
    print(f"  admonitions           {ad['total']:4}  ({ad['back_to_back']} directly after another, "
          f"{ad['after_code']} directly after a code block, "
          f"{ad['by_type'].get('tip', 0) + ad['by_type'].get('hint', 0)} tip or hint)")
    print(f"  reader-names          {len(res['reader_names']):4}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as fh:
            fh.write(to_md(res))
    print("Read as text, not built. Open each line before you quote it.")


if __name__ == "__main__":
    main()
