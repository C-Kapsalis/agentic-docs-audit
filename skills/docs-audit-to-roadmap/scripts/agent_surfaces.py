#!/usr/bin/env python3
"""Check what a docs site offers an agent reader, and report only what was observed.

Usage:
  agent_surfaces.py https://docs.example.com/product/ [--sample 5] [--json out.json]

It makes plain GET requests to the site you name, so run it only against a site
you are allowed to fetch, from a machine that can reach it. It checks, in the
order that matters to an agent (finding the content comes before reading it):

  1. an index for agents at <base>/llms.txt
  2. whether the index links to Markdown or to HTML pages
  3. for a sample of pages: a Markdown version, and a link back to the index
     near the top of that Markdown

Every line of output is an observation with its status code. A check that could
not be made is reported as "not observed", never as a pass or a failure.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "docs-audit-to-roadmap/agent_surfaces (+manual audit)"


def get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/markdown, text/plain, text/html"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(400_000).decode("utf-8", errors="replace")
            return {"url": url, "status": r.status, "type": r.headers.get("Content-Type", ""), "body": body}
    except urllib.error.HTTPError as e:
        return {"url": url, "status": e.code, "type": e.headers.get("Content-Type", "") if e.headers else "", "body": ""}
    except Exception as e:  # network errors, timeouts, bad TLS
        return {"url": url, "status": None, "type": "", "body": "", "error": str(e)}


def obs(check, result, detail, evidence):
    return {"check": check, "result": result, "detail": detail, "evidence": evidence}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base", help="address of the docs set, for example https://docs.example.com/product/")
    ap.add_argument("--sample", type=int, default=5, help="how many pages to sample (default 5)")
    ap.add_argument("--json", help="also write the observations to this file")
    a = ap.parse_args()
    base = a.base if a.base.endswith("/") else a.base + "/"
    out = []

    idx = get(urllib.parse.urljoin(base, "llms.txt"))
    ev = f"GET {idx['url']} -> {idx['status']} {idx['type']}".strip()
    if idx["status"] is None:
        out.append(obs("index for agents", "not observed", idx.get("error", "request failed"), ev))
        links = []
    elif idx["status"] != 200:
        out.append(obs("index for agents", "absent", "no llms.txt at this address", ev))
        links = []
    else:
        links = re.findall(r"\]\(([^)\s]+)\)", idx["body"])
        first = next((l for l in idx["body"].splitlines() if l.strip()), "")
        out.append(obs("index for agents", "present", f"{len(links)} links. First line: {first[:80]}", ev))
        if "html" in idx["type"].lower():
            out.append(obs("index content type", "problem", "llms.txt is served as HTML", ev))
        md = [l for l in links if l.split("#")[0].split("?")[0].endswith(".md")]
        if links:
            kind = "present" if len(md) == len(links) else ("partial" if md else "absent")
            out.append(obs("index links to Markdown", kind, f"{len(md)} of {len(links)} links end in .md", ev))

    pages = [urllib.parse.urljoin(idx["url"], l) for l in links][: a.sample] if links else [base]
    for url in pages:
        clean = url.split("#")[0]
        if clean.endswith(".md"):
            candidates = [clean]
        elif clean.endswith((".html", ".htm")):
            candidates = [clean.rsplit(".", 1)[0] + ".md"]
        else:
            candidates = [clean.rstrip("/") + ".md", clean.rstrip("/") + "/index.md"]
        found = None
        for c in candidates:
            r = get(c)
            if r["status"] == 200 and "html" not in r["type"].lower():
                found = r
                break
        if found is None:
            tried = ", ".join(candidates)
            out.append(obs("Markdown version of page", "absent", clean, f"tried {tried}"))
            continue
        ev = f"GET {found['url']} -> 200 {found['type']}"
        out.append(obs("Markdown version of page", "present", clean, ev))
        head = "\n".join(found["body"].splitlines()[:25])
        back = "llms.txt" in head
        out.append(obs("Markdown page links back to the index", "present" if back else "absent",
                       "in the first 25 lines" if back else "no mention of llms.txt in the first 25 lines", ev))

    for o in out:
        print(f"[{o['result']}] {o['check']}: {o['detail']}\n    {o['evidence']}")
    print("\nThese are observations of one fetch each. Label them `ran` in the audit, with today's date.")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"base": base, "observations": out}, fh, indent=2)
    sys.exit(0)


if __name__ == "__main__":
    main()
