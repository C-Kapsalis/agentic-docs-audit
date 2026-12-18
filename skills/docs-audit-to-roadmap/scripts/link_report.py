#!/usr/bin/env python3
"""Report where a docs set's external links go, and how many of them nobody checks.

Usage:
  link_report.py --docs PATH/TO/docs [--label "main at 5a6cee3"]
                 [--json out.json] [--md out.md]
                 [--probe] [--limit 200] [--host docs.example.com] [--workers 6]

A link check that passes says little. A redirect counts as a pass, an ignore
list can skip half the links, and a link can load and still not be the page its
text names. This script reads the .rst and .md sources and reports:

  never-checked     External addresses that the project's own link check skips,
                    by the pattern in `linkcheck_ignore` (Sphinx conf.py) that
                    skips them, plus patterns that match nothing and patterns
                    that an earlier, broader one already covers.
  odd-scheme        An address whose scheme is a misspelling of http or https,
                    such as "hhttps". A link check reports these as unchecked,
                    not as broken.
  one-address-many-labels
                    Different link texts on one page that open the same
                    address. One of them probably names something else.
  site-root         A link whose text promises a page and whose address is a
                    site's front page.
  tracker-link      A link to an issue or a pull request, with the sentence it
                    sits in. If the page gives it as the reason for an extra
                    step, look up its state: the reason may have expired.

With --probe it also requests each address once (never-checked ones included)
and reports, as observations with the date:

  broken            The request failed or returned 4xx or 5xx.
  redirected        Where the address lands now.
  lands-elsewhere   The landing address no longer carries the page's name, or
                    several different addresses now land on the same one.

--probe makes plain GET requests, so use it only from a machine that may reach
those sites. "Not observed" means the request could not be made. It is not a
pass and not a failure. Whether a link lands on the page its text names is for
a person to judge: the script only narrows down where to look.
"""
import argparse
import ast
import concurrent.futures
import datetime as dt
import difflib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter, OrderedDict, defaultdict
from urllib.parse import urlparse

UA = "docs-audit-to-roadmap/link_report (+manual audit)"
URL = re.compile(r"\b([a-z][a-z0-9+.-]{2,9})://[^\s<>`\"')\]]+", re.I)
RST_LINK = re.compile(r"`([^`<]+?)\s*<([a-z][a-z0-9+.-]*://[^<>\s]+)>`_*", re.I)
MD_LINK = re.compile(r"\[([^\]]+)\]\(([a-z][a-z0-9+.-]*://[^)\s]+)\)", re.I)
TRACKER = re.compile(r"/(issues|pull|pulls|merge_requests|bugs?)/\d+|[?&]id=\d+", re.I)
REASON = re.compile(r"\b(due to|because of|workaround|work around|until|avoids?|necessary|known issue|"
                    r"this (issue|bug)|TODO|fixed)\b", re.I)
SKIP_DIRS = ("_build", "node_modules")


def sources(docs):
    for root, dirs, files in os.walk(docs):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x not in SKIP_DIRS and "venv" not in x)
        for name in sorted(files):
            if name.endswith((".rst", ".md", ".txt")) and name != "requirements.txt":
                full = os.path.join(root, name)
                yield os.path.relpath(full, docs).replace(os.sep, "/"), full


def read_ignore(docs):
    conf = os.path.join(docs, "conf.py")
    if not os.path.isfile(conf):
        return None
    text = open(conf, encoding="utf-8", errors="replace").read()
    m = re.search(r"^linkcheck_ignore\s*=\s*(\[.*?^\])", text, re.S | re.M)
    if not m:
        return []
    try:
        return [p for p in ast.literal_eval(m.group(1)) if isinstance(p, str)]
    except (ValueError, SyntaxError):
        return None


def collect(docs):
    urls = defaultdict(list)       # address -> ["file:line"]
    labels = defaultdict(set)      # (file, address) -> {label}
    context = {}                   # address -> first sentence it sits in
    for rel, full in sources(docs):
        with open(full, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
        for n, line in enumerate(lines, 1):
            for m in URL.finditer(line):
                u = m.group(0).rstrip(".,;:")
                urls[u].append(f"{rel}:{n}")
                context.setdefault(u, " ".join(line.split())[:220])
            for rx in (RST_LINK, MD_LINK):
                for m in rx.finditer(line):
                    labels[(rel, m.group(2).rstrip(".,;:"))].add(" ".join(m.group(1).split()))
    return urls, labels, context


def fetch(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"status": r.status, "final": r.geturl()}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "final": e.geturl() or url}
    except Exception as e:  # DNS, TLS, timeout
        return {"status": None, "final": None, "error": str(e)[:120]}


def misspelt_scheme(u):
    """A scheme that is nearly http or https, such as hhttps or htps. Other schemes are left alone."""
    scheme = u.split("://", 1)[0].lower()
    if scheme in ("http", "https"):
        return False
    return max(difflib.SequenceMatcher(None, scheme, good).ratio() for good in ("http", "https")) >= 0.75


def path_parts(u):
    return [p for p in urlparse(u).path.split("/") if p]


def lands_elsewhere(url, final):
    """The address named a page, and the landing address no longer carries that page's name."""
    a = path_parts(url)
    if not a:
        return False
    last = re.sub(r"\.(html?|md)$", "", a[-1]).lower()
    return not path_parts(final) or last not in final.lower()


def run(a):
    urls, labels, context = collect(a.docs)
    web = {u: w for u, w in urls.items() if u.lower().startswith(("http://", "https://"))}
    res = OrderedDict(label=a.label, docs=os.path.abspath(a.docs), date=dt.date.today().isoformat(),
                      addresses=len(web))

    # ---- what the project's own check skips
    patterns = read_ignore(a.docs)
    ignored = {}
    if patterns is None:
        res["never_checked"] = {"observed": False, "why": "no conf.py with a readable linkcheck_ignore list"}
    else:
        compiled = []
        for p in patterns:
            try:
                compiled.append((p, re.compile(p)))
            except re.error:
                pass
        first, anyhit = Counter(), Counter()
        for u, where in web.items():
            hit = None
            for p, rx in compiled:
                if rx.match(u):
                    anyhit[p] += 1
                    hit = hit or p
            if hit:
                first[hit] += 1
                ignored[u] = {"pattern": hit, "where": where}
        res["never_checked"] = {
            "observed": True, "addresses": len(ignored),
            "share_percent": round(100 * len(ignored) / len(web)) if web else 0,
            "by_pattern": dict(first.most_common()),
            "patterns_that_match_nothing": [p for p, _ in compiled if not anyhit[p]],
            "patterns_covered_by_an_earlier_one": [p for p, _ in compiled if anyhit[p] and not first[p]],
            "items": ignored}

    # ---- text-only findings
    res["odd_scheme"] = [{"address": u, "where": w} for u, w in sorted(urls.items()) if misspelt_scheme(u)]
    many = defaultdict(lambda: defaultdict(set))
    for (rel, u), ls in labels.items():
        many[rel][u.split("#")[0].rstrip("/")] |= ls
    res["one_address_many_labels"] = [
        {"file": rel, "address": u, "labels": sorted(ls)}
        for rel, per in sorted(many.items()) for u, ls in sorted(per.items())
        if len({l.lower() for l in ls}) > 1]
    res["site_root"] = sorted(
        ({"file": rel, "address": u, "label": l} for (rel, u), ls in labels.items() for l in ls
         if not path_parts(u) and not urlparse(u).fragment and len(l.split()) >= 3
         and not re.search(r"\b(documentation|docs|home ?page|website|site|project)\b", l, re.I)),
        key=lambda x: (x["file"], x["address"]))
    res["tracker_links"] = [{"address": u, "where": w, "sentence": context[u],
                             "given_as_reason": bool(REASON.search(context[u]))}
                            for u, w in sorted(web.items()) if TRACKER.search(u)]
    res["tracker_links"].sort(key=lambda x: not x["given_as_reason"])

    # ---- observations
    if a.probe:
        todo = sorted(u for u in web if not a.host or urlparse(u).netloc.endswith(a.host))
        todo = todo[: a.limit] if a.limit else todo
        def observe(u):
            r = fetch(u, a.timeout)
            item = {"address": u, "where": web[u], "status": r["status"], "lands_at": r.get("final"),
                    "skipped_by_own_check": u in ignored}
            if r["status"] is None:
                item["verdict"] = "not observed"
                item["error"] = r.get("error", "")
            elif r["status"] >= 400:
                item["verdict"] = "broken"
            elif r["final"] and r["final"].rstrip("/") != u.split("#")[0].rstrip("/"):
                item["verdict"] = "lands-elsewhere" if lands_elsewhere(u, r["final"]) else "redirected"
            else:
                item["verdict"] = "loads"
            return item

        obs = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.workers)) as pool:
            for n, item in enumerate(pool.map(observe, todo), 1):
                obs.append(item)
                if n % 50 == 0:
                    print(f"  ... {n} of {len(todo)} requested", file=sys.stderr)
        # several different pages that now land on one address: at most one of them is right
        by_final = defaultdict(set)
        for o in obs:
            if o["verdict"] in ("redirected", "lands-elsewhere"):
                by_final[o["lands_at"].split("#")[0].rstrip("/")].add(o["address"].split("#")[0].rstrip("/"))
        for o in obs:
            if o["verdict"] == "redirected" and len(by_final[o["lands_at"].split("#")[0].rstrip("/")]) > 1:
                o["verdict"] = "lands-elsewhere"
        res["observed"] = {"requested": len(todo), "of": len(web),
                           "verdicts": dict(Counter(o["verdict"] for o in obs)), "items": obs}
    return res


def to_md(res):
    out = [f"# Link report: {res['label'] or res['docs']}", "",
           f"{res['addresses']} distinct external addresses in the sources. Read on {res['date']}.", ""]
    nc = res["never_checked"]
    if nc.get("observed"):
        out += ["## Never checked by the project's own link check", "",
                f"{nc['addresses']} of {res['addresses']} ({nc['share_percent']}%).", "",
                "| Pattern | Addresses it skips |", "|---|---|"]
        out += [f"| `{p}` | {n} |" for p, n in nc["by_pattern"].items()]
        out += [f"| `{p}` | 0: matches nothing |" for p in nc["patterns_that_match_nothing"]]
        out += [f"| `{p}` | covered by an earlier pattern |" for p in nc["patterns_covered_by_an_earlier_one"]] + [""]
    for key, title, cols in (
            ("odd_scheme", "Addresses with a misspelt scheme", ("address", "where")),
            ("one_address_many_labels", "One address under several link texts", ("file", "address", "labels")),
            ("site_root", "Link text that promises a page, address that is a front page", ("file", "label", "address")),
            ("tracker_links", "Issues and pull requests given as the reason for something",
             ("where", "address", "sentence"))):
        rows_ = [x for x in res[key] if x.get("given_as_reason", True)]
        if rows_:
            out += [f"## {title}", "", "| " + " | ".join(c.capitalize() for c in cols) + " |", "|" + "---|" * len(cols)]
            for x in rows_:
                cells = [", ".join(x[c]) if isinstance(x[c], list) else str(x[c]) for c in cols]
                out.append("| " + " | ".join(c.replace("|", "/")[:160] for c in cells) + " |")
            out.append("")
    if "observed" in res:
        ob = res["observed"]
        out += [f"## Observed on {res['date']}", "",
                f"{ob['requested']} of {ob['of']} requested: " +
                ", ".join(f"{n} {v}" for v, n in sorted(ob["verdicts"].items())) + ".", "",
                "| Verdict | Address | Lands at | Where | Skipped by own check |", "|---|---|---|---|---|"]
        for o in ob["items"]:
            if o["verdict"] != "loads":
                out.append(f"| {o['verdict']} ({o['status']}) | {o['address']} | {o.get('lands_at') or ''} | "
                           f"{', '.join(o['where'][:3])} | {'yes' if o['skipped_by_own_check'] else ''} |")
        out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--docs", required=True, help="the docs source folder (the one that holds conf.py, if any)")
    ap.add_argument("--label", default="")
    ap.add_argument("--json")
    ap.add_argument("--md")
    ap.add_argument("--probe", action="store_true", help="request each address once and record where it lands")
    ap.add_argument("--limit", type=int, default=0, help="with --probe: request at most this many")
    ap.add_argument("--timeout", type=int, default=15)
    ap.add_argument("--workers", type=int, default=6, help="with --probe: requests in flight at once")
    ap.add_argument("--host", default="", help="with --probe: request only addresses on this host")
    a = ap.parse_args()
    if not os.path.isdir(a.docs):
        sys.exit(f"No folder at {a.docs}")
    res = run(a)
    print(f"{res['label'] or res['docs']}: {res['addresses']} distinct external addresses")
    nc = res["never_checked"]
    if nc.get("observed"):
        print(f"  never checked by the project's own link check: {nc['addresses']} ({nc['share_percent']}%), "
              f"{len(nc['patterns_that_match_nothing'])} pattern(s) match nothing, "
              f"{len(nc['patterns_covered_by_an_earlier_one'])} covered by an earlier one")
    else:
        print(f"  never checked: not observed ({nc['why']})")
    print(f"  odd-scheme                {len(res['odd_scheme'])}")
    print(f"  one-address-many-labels   {len(res['one_address_many_labels'])}")
    print(f"  site-root                 {len(res['site_root'])}")
    print(f"  tracker-link              {len(res['tracker_links'])}  "
          f"({sum(1 for x in res['tracker_links'] if x['given_as_reason'])} given as the reason for something)")
    if "observed" in res:
        ob = res["observed"]
        print(f"  observed on {res['date']}: {ob['requested']} of {ob['of']} requested: "
              + ", ".join(f"{n} {v}" for v, n in sorted(ob["verdicts"].items())))
    else:
        print("  where the links land: not observed (run with --probe from a machine that may reach them)")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as fh:
            fh.write(to_md(res))


if __name__ == "__main__":
    main()
