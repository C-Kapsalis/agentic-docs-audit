#!/usr/bin/env python3
"""docs-audit-to-roadmap: keep one audit.json honest and build its outputs.

Everything the method produces lives in one file, audit.json. This script never
decides anything about the docs. It checks that what a person or an agent wrote
there follows the method's rules, says which phase is open, counts from the data,
and builds the outline sheet and the Markdown tables.

Commands:
  init        create a working folder with an empty audit.json
  inventory   list the pages of a docs source tree (optionally into audit.json)
  validate    check vocabulary, references and the evidence rules
  verify      check that each finding's quote is on its page, at its lines
  status      name the open phase and its open question
  gate N      check phase N's exit condition and its approval
  count       count stop and job states per version, from the data
  questions   print the open questions as a numbered round
  sheet       build the outline sheet (xlsx, or CSV if openpyxl is missing)
  render      write jobs.md, build-order.md and questions.md

Only the standard library is required. `sheet` uses openpyxl when installed.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
from collections import Counter, OrderedDict

STATES = ["Works", "Interrupted", "Missing", "Wrong version", "Unknown", "Not applicable", "Unchecked"]
BROKEN = {"Interrupted", "Missing", "Wrong version"}
EVIDENCE = ["ran", "read", "unchecked"]
ACTIONS = ["New", "Rewrite", "Keep", "Link out", "Retire"]
PRIORITIES = ["Must-have", "Next", "Later"]
STATUSES = ["Proposed", "Agreed", "In progress", "In review", "Published"]
SECTIONS = ["Tutorial", "How-to", "Reference", "Explanation"]
TRIAGE1 = ["P1", "P2", "P3"]
NEEDS = ["none", "fact", "decision"]
# Words that claim a failure. A finding that rests on a source read can say the page
# disagrees with the source. It cannot say what happens when someone runs it.
FAILS = re.compile(
    r"\b(fails?|failed|failing|breaks?|broken|crash\w*|errors? out|syntax error|"
    r"does(?:n't| not) (?:work|run|start)|won't (?:work|run|start)|will not (?:work|run|start))\b", re.I)

PHASES = OrderedDict([
    (1, ("Snapshot, readers and jobs", "Who comes to these docs, and to finish what?", 1)),
    (2, ("Follow each job through the pages", "Where does each job end today?", None)),
    (3, ("Direction", "Given where the product is going, what is this plan for?", 2)),
    (4, ("Causes, rules and the target outline", "What structure stops the same problems from coming back?", None)),
    (5, ("The outline sheet", "Can the team challenge this row by row?", 3)),
    (6, ("Issues and build order", "In what order does the work finish jobs?", 4)),
    (7, ("Evidence pack and method note", "Could a colleague repeat this on another set?", None)),
])

SKELETON = {
    "schema_version": 1,
    "product": "",
    "snapshot": {
        "repository": "", "date": "", "contacts": [],
        "versions": [],
        "assumptions_confirmed": {"tooling_current": False, "site_final": False, "by": "", "date": ""},
    },
    "readers": [], "paths": [], "jobs": [], "runs": [], "pages_today": [],
    "guidance": [], "questions": [], "causes": [], "rules": [],
    "outline": [], "frozen": [], "findings": [],
    "build_order": [], "lanes": {"parallel": [], "parked": []},
    "decisions": [], "approvals": [], "limits": [],
}


# ---------------------------------------------------------------- helpers

def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        sys.exit(f"No audit file at {path}. Run: audit.py init --product NAME --dir DIR")
    except json.JSONDecodeError as exc:
        sys.exit(f"{path} is not valid JSON: {exc}")
    for key, val in SKELETON.items():
        data.setdefault(key, json.loads(json.dumps(val)))
    data["lanes"].setdefault("parallel", [])
    data["lanes"].setdefault("parked", [])
    return data


def save(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def blank(v):
    return v is None or (isinstance(v, str) and not v.strip()) or v == [] or v == {}


def version_ids(d):
    return [v.get("id") for v in d["snapshot"].get("versions", [])]


def version_label(d, vid):
    for v in d["snapshot"].get("versions", []):
        if v.get("id") == vid:
            return v.get("label") or vid
    return vid


def cells(d):
    """Yield (where, cell) for every state cell: job results per version, and the stops of each path."""
    for j in d["jobs"]:
        for vid, res in (j.get("results") or {}).items():
            yield f"job {j.get('id')} [{vid}]", res
    for p in d["paths"]:
        for i, s in enumerate(p.get("stops") or [], 1):
            yield f"path {p.get('id')} stop {i} ({s.get('name', '?')})", s


def issue_refs(text):
    return re.findall(r"#\d+", text or "")


def approved(d, gate):
    return [a for a in d["approvals"] if a.get("gate") == gate and not blank(a.get("by"))]


# ---------------------------------------------------------------- validate

def validate(d):
    """Return (errors, warnings). Errors break a rule of the method."""
    err, warn = [], []
    vids = version_ids(d)
    reader_ids = {r.get("id") for r in d["readers"]}
    finding_ids = {f.get("id") for f in d["findings"]}
    question_ids = {q.get("id") for q in d["questions"]}

    if len(set(vids)) != len(vids):
        err.append("snapshot.versions: version ids must be unique")
    for v in d["snapshot"].get("versions", []):
        if blank(v.get("commit")):
            err.append(f"version {v.get('id')}: no commit recorded. Line numbers mean nothing without one")

    for r in d["readers"]:
        rid = r.get("id")
        if r.get("kind") not in ("human", "agent"):
            err.append(f"reader {rid}: kind must be 'human' or 'agent'")
        if r.get("source") not in ("sketched", "interviewed"):
            err.append(f"reader {rid}: source must be 'sketched' or 'interviewed'. Never present a sketch as research")
        for key in ("name", "done_when"):
            if blank(r.get(key)):
                err.append(f"reader {rid}: '{key}' is empty")

    for j in d["jobs"]:
        jid = j.get("id")
        if j.get("reader") not in reader_ids:
            err.append(f"job {jid}: reader '{j.get('reader')}' is not in readers")
        if blank(j.get("job")):
            err.append(f"job {jid}: the job has no wording")
        for vid in (j.get("results") or {}):
            if vid not in vids:
                err.append(f"job {jid}: result for unknown version '{vid}'")

    for p in d["paths"]:
        pid = p.get("id")
        if p.get("reader") not in reader_ids:
            err.append(f"path {pid}: reader '{p.get('reader')}' is not in readers")
        if blank(p.get("question")):
            err.append(f"path {pid}: the reader's question has no wording")
        if not p.get("stops"):
            err.append(f"path {pid}: a path needs at least one stop")

    for where, c in cells(d):
        st, ev = c.get("state", "Unchecked"), c.get("evidence", "unchecked")
        if st not in STATES:
            err.append(f"{where}: state '{st}' is not one of {', '.join(STATES)}")
            continue
        if ev not in EVIDENCE:
            err.append(f"{where}: evidence '{ev}' is not one of {', '.join(EVIDENCE)}")
            continue
        if st in ("Works", "Interrupted", "Wrong version") and ev == "unchecked":
            err.append(f"{where}: '{st}' is a claim about a page, so it needs 'ran' or 'read'")
        if st == "Missing" and ev == "unchecked":
            err.append(f"{where}: 'Missing' needs 'read': the inventory searched, with the terms tried in 'reason'")
        if st not in ("Unchecked", "Not applicable") and blank(c.get("reason")):
            err.append(f"{where}: '{st}' has no one-line reason")
        if st == "Works" and ev == "read":
            warn.append(f"{where}: 'Works' rests on a source read. Nobody ran it, so say so wherever it is reported")
        if ev == "ran" and blank(c.get("run")):
            warn.append(f"{where}: evidence is 'ran' and no run record id is given in 'run'")
        if c.get("finding") and c["finding"] not in finding_ids:
            err.append(f"{where}: finding '{c['finding']}' does not exist")

    run_ids = {r.get("id") for r in d["runs"]}
    for where, c in cells(d):
        if c.get("run") and c["run"] not in run_ids:
            err.append(f"{where}: run '{c['run']}' is not in runs")

    for f in d["findings"]:
        fid = f.get("id")
        for key in ("page", "quote", "consequence", "change", "done_test", "branch"):
            if blank(f.get(key)):
                err.append(f"finding {fid}: '{key}' is empty")
        if f.get("evidence") not in ("ran", "read"):
            err.append(f"finding {fid}: evidence must be 'ran' or 'read'")
        if f.get("triage1") and f["triage1"] not in TRIAGE1:
            err.append(f"finding {fid}: triage1 must be one of {', '.join(TRIAGE1)}")
        if not isinstance(f.get("required"), bool):
            err.append(f"finding {fid}: 'required' must be true (a checkable error) or false (style or flow)")
        if f.get("evidence") == "read" and FAILS.search(f.get("consequence") or ""):
            word = FAILS.search(f["consequence"]).group(0)
            warn.append(f"finding {fid}: evidence is 'read' and the consequence says \"{word}\". A read shows that "
                        "the page disagrees with the source. Run it, or say what the source shows")
        if not blank(f.get("needs")) and f["needs"] not in NEEDS:
            err.append(f"finding {fid}: needs must be one of {', '.join(NEEDS)}")
        if f.get("needs") in ("fact", "decision") and blank(f.get("waits_for")):
            warn.append(f"finding {fid}: needs a {f['needs']} and 'waits_for' doesn't say which question or issue")

    no_needs = [f.get("id") for f in d["findings"] if blank(f.get("needs"))]
    if no_needs:
        warn.append(f"{len(no_needs)} finding(s) don't say who can close them in 'needs' (none, fact or decision): "
                    + ", ".join(str(x) for x in no_needs[:8]) + (" ..." if len(no_needs) > 8 else ""))
    by_issue = {}
    for f in d["findings"]:
        for ref in issue_refs(f.get("issue")):
            by_issue.setdefault(ref, []).append(f)
    for ref, group in sorted(by_issue.items(), key=lambda kv: int(kv[0][1:])):
        needs = sorted({f["needs"] for f in group if not blank(f.get("needs"))})
        if len(needs) > 1:
            err.append(f"issue {ref} holds findings that need different things ({', '.join(needs)}). "
                       "One change can't close it. Split the ones that wait for an answer into their own issue")
        repos = sorted({f["repository"] for f in group if not blank(f.get("repository"))})
        if len(repos) > 1:
            err.append(f"issue {ref} holds findings in different repositories ({', '.join(repos)}). "
                       "File one issue per repository and link them")

    for i, row in enumerate(d["outline"], 1):
        tag = f"outline row {i} ({row.get('page', '?')})"
        if row.get("version") not in vids:
            err.append(f"{tag}: unknown version '{row.get('version')}'")
        if row.get("section") not in SECTIONS:
            err.append(f"{tag}: section must be one of {', '.join(SECTIONS)}")
        if row.get("action") not in ACTIONS:
            err.append(f"{tag}: action must be one of {', '.join(ACTIONS)}")
        if row.get("priority") not in PRIORITIES:
            err.append(f"{tag}: priority must be one of {', '.join(PRIORITIES)}")
        if row.get("status", "Proposed") not in STATUSES:
            err.append(f"{tag}: status must be one of {', '.join(STATUSES)}")
        if row.get("reader") not in reader_ids:
            err.append(f"{tag}: reader '{row.get('reader')}' is not in readers")
        if row.get("question") and row["question"] not in question_ids:
            err.append(f"{tag}: question '{row['question']}' does not exist")
        if row.get("status") in STATUSES[1:] and blank(row.get("owner")):
            err.append(f"{tag}: status '{row['status']}' needs an owner. A row is agreed when it has an owner and a ticket")
        if blank(row.get("today")):
            err.append(f"{tag}: 'today' is empty")

    for q in d["questions"]:
        if blank(q.get("unblocks")):
            err.append(f"question {q.get('id')}: say what waits for the answer in 'unblocks'")
        if q.get("kind", "fact") not in ("fact", "decision"):
            err.append(f"question {q.get('id')}: kind must be 'fact' (someone knows the answer) or 'decision'")
        if q.get("kind") == "decision" and blank(q.get("answer")) and blank(q.get("recommended")):
            warn.append(f"question {q.get('id')}: a decision with no recommended answer. Say which answer you would pick")

    for c in d["causes"]:
        if blank(c.get("example")):
            err.append(f"cause {c.get('id')}: needs one example from the pages")
    for r in d["rules"]:
        if r.get("from") not in ("guidance", "finding"):
            err.append(f"rule {r.get('id')}: 'from' must be 'guidance' or 'finding'")
        if blank(r.get("broken_where")):
            err.append(f"rule {r.get('id')}: show where today's pages break it")

    musts = [r for r in d["outline"] if r.get("priority") == "Must-have"]
    if d["outline"] and len(musts) * 3 > len(d["outline"]):
        warn.append(f"{len(musts)} of {len(d['outline'])} outline rows are Must-have. Keep the must-haves few")
    return err, warn


# ---------------------------------------------------------------- gates

def phase_problems(d, n):
    """Return the list of unmet exit conditions for phase n."""
    p = []
    snap = d["snapshot"]
    if n == 1:
        if blank(snap.get("repository")):
            p.append("snapshot.repository is empty")
        if not snap.get("versions"):
            p.append("no version with a branch and a commit is recorded")
        ac = snap.get("assumptions_confirmed", {})
        if not (ac.get("tooling_current") and ac.get("site_final") and not blank(ac.get("by"))):
            p.append("nobody has confirmed that the tooling is current and the site is at its final address")
        if not d["pages_today"]:
            p.append("the page inventory (pages_today) is empty")
        if not d["readers"]:
            p.append("no reader cards")
        if not any(r.get("kind") == "agent" for r in d["readers"]):
            p.append("no agent reader card")
        if not d["jobs"]:
            p.append("no jobs")
        if not d["paths"]:
            p.append("no paths (a reader's question and the stops they would pass)")
        with_path = {x.get("reader") for x in d["paths"]}
        for r in d["readers"]:
            if r.get("id") not in with_path and not r.get("set_aside"):
                p.append(f"reader {r.get('id')} has no path")
    elif n == 2:
        if not d["runs"]:
            p.append("no hands-on run is recorded. A newcomer run of the entry path is the strongest evidence")
        named = " ".join(d["limits"]).lower()
        for where, c in cells(d):
            if c.get("state", "Unchecked") == "Unchecked":
                if "unchecked" not in named:
                    p.append(f"{where} is still Unchecked and the limits don't name unchecked areas")
                    break
        for vid in version_ids(d):
            if not any(vid in (j.get("results") or {}) for j in d["jobs"]):
                p.append(f"no job has a result for version '{vid}'")
    elif n == 3:
        if not d["guidance"]:
            p.append("no guidance recorded (direction and its implication for the plan)")
        for g in d["guidance"]:
            if blank(g.get("implication")):
                p.append("a guidance row has no implication for the plan")
                break
        if not d["questions"]:
            p.append("no questions for engineering are recorded")
        for f in d["findings"]:
            if blank(f.get("branch")):
                p.append(f"finding {f.get('id')} has no branch")
    elif n == 4:
        if not d["causes"]:
            p.append("no causes")
        if not d["rules"]:
            p.append("no rules")
        pages = {r.get("page") for r in d["outline"]}
        for path in d["paths"]:
            for i, c in enumerate(path.get("stops") or [], 1):
                if c.get("state") in BROKEN and blank(c.get("finding")) and blank(c.get("issue")) \
                        and c.get("outline_page") not in pages:
                    p.append(f"path {path.get('id')} stop {i} ({c.get('name')}) is {c.get('state')} and points to "
                             "no finding, no issue and no outline row")
        for f in d["findings"]:
            if blank(f.get("triage1")):
                p.append(f"finding {f.get('id')} has no first triage (P1, P2 or P3)")
    elif n == 5:
        if not d["outline"]:
            p.append("the outline is empty")
        if not d["pages_today"]:
            p.append("the current pages tab is empty")
        for row in d["pages_today"]:
            if blank(row.get("in_outline")):
                p.append(f"current page '{row.get('page')}' doesn't say whether it is in the target outline")
        for row in d["outline"]:
            if row.get("priority") == "Must-have" and blank(row.get("owner")):
                p.append(f"must-have '{row.get('page')}' has no owner")
        for q in d["questions"]:
            if blank(q.get("owner")) and blank(q.get("answer")):
                p.append(f"question {q.get('id')} has no answer and no owner")
    elif n == 6:
        placed = set()
        for s in d["build_order"]:
            placed.update(s.get("issues") or [])
            if blank(s.get("finishes")):
                p.append(f"build step {s.get('step')} doesn't say which job it finishes")
        for lane in d["lanes"]["parallel"]:
            placed.update(lane.get("issues") or [])
        for item in d["lanes"]["parked"]:
            placed.add(item.get("issue"))
            if blank(item.get("why")):
                p.append(f"parked issue {item.get('issue')} has no reason")
        if not d["build_order"]:
            p.append("no build order")
        known = set()
        for f in d["findings"]:
            if blank(f.get("issue")) and blank(f.get("held_because")):
                p.append(f"finding {f.get('id')} is neither filed nor held with a reason")
            known.update(issue_refs(f.get("issue")))
        for row in d["outline"] + d["frozen"]:
            known.update(issue_refs(row.get("issue")))
        for ref in sorted(known - placed, key=lambda s: int(s[1:])):
            p.append(f"issue {ref} is on no build step and in no lane")
        if not d["decisions"]:
            p.append("no decisions recorded")
    elif n == 7:
        text = " ".join(d["limits"]).lower()
        if not d["limits"]:
            p.append("no limits written")
        else:
            if "ran" not in text or "read" not in text:
                p.append("the limits don't say what was ran and what was only read")
            if not any(w in text for w in ("one person", "interview", "reader evidence")):
                p.append("the limits don't say whose experience the reader evidence comes from")
    gate = PHASES[n][2]
    if gate and not approved(d, gate):
        p.append(f"gate {gate} has no approval recorded (approvals: gate, by, date)")
    return p


# ---------------------------------------------------------------- commands

def cmd_init(a):
    os.makedirs(os.path.join(a.dir, "runs"), exist_ok=True)
    os.makedirs(os.path.join(a.dir, "findings"), exist_ok=True)
    path = os.path.join(a.dir, "audit.json")
    if os.path.exists(path):
        sys.exit(f"{path} already exists. Nothing written")
    data = json.loads(json.dumps(SKELETON))
    data["product"] = a.product
    data["snapshot"]["date"] = dt.date.today().isoformat()
    save(path, data)
    print(f"Created {path}. Open phase: 1. {PHASES[1][1]}")


def page_title(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = [l.rstrip("\n") for _, l in zip(range(60), fh)]
    except OSError:
        return ""
    if path.endswith(".md"):
        for l in lines:
            if l.startswith("# "):
                return l[2:].strip()
        return ""
    for i in range(len(lines) - 1):
        under = lines[i + 1].strip()
        if lines[i].strip() and len(under) >= 3 and len(set(under)) == 1 and under[0] in "=-~#*^\"" \
                and not (len(set(lines[i].strip())) == 1 and lines[i].strip()[0] in "=-~#*^\""):
            return lines[i].strip()
    return ""


def cmd_inventory(a):
    names = {"tutorial": "Tutorial", "tutorials": "Tutorial", "how-to": "How-to", "howto": "How-to",
             "how-to-guides": "How-to", "reference": "Reference", "explanation": "Explanation"}
    rows = []
    for root, dirs, files in os.walk(a.docs):
        dirs[:] = sorted(x for x in dirs if not x.startswith((".", "_")))
        for name in sorted(files):
            if not name.endswith((".rst", ".md")):
                continue
            rel = os.path.relpath(os.path.join(root, name), a.docs).replace(os.sep, "/")
            parts = rel.split("/")
            section = names.get(parts[0].lower(), "Other") if len(parts) > 1 else "Other"
            group = parts[1] if len(parts) > 2 else ""
            rows.append({"section": section, "group": group, "page": page_title(os.path.join(root, name)) or rel,
                         "path": rel, "pending_change": "", "describes": "", "in_outline": "", "issue": ""})
    if a.write:
        d = load(a.file)
        have = {r.get("path") for r in d["pages_today"]}
        new = [r for r in rows if r["path"] not in have]
        d["pages_today"].extend(new)
        save(a.file, d)
        print(f"{len(rows)} pages found, {len(new)} added to pages_today in {a.file}")
    else:
        json.dump(rows, sys.stdout, indent=2, ensure_ascii=False)
        print()
    by = Counter(r["section"] for r in rows)
    print("By section: " + ", ".join(f"{k} {v}" for k, v in sorted(by.items())), file=sys.stderr)


def cmd_validate(a):
    d = load(a.file)
    err, warn = validate(d)
    for w in warn:
        print(f"warning: {w}")
    for e in err:
        print(f"error: {e}")
    print(f"{len(err)} error(s), {len(warn)} warning(s)")
    sys.exit(1 if err else 0)


def _norm(text):
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", text).strip()


def verify_finding(f, docs):
    """Return (verdict, detail) for one finding against a docs tree checked out on its branch."""
    path = os.path.join(docs, f.get("page") or "")
    if not os.path.isfile(path):
        return "page missing", f"no file at {f.get('page')}"
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    quote = _norm(f.get("quote") or "")
    if not quote:
        return "no quote", ""
    m = re.match(r"\s*(\d+)\s*(?:[-\u2013]\s*(\d+))?", str(f.get("lines") or ""))
    if m:
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        if quote in _norm(" ".join(lines[max(lo - 1, 0):hi])):
            return "at the stated lines", f"{lo}-{hi}" if hi != lo else str(lo)
    whole = _norm(" ".join(lines))
    if quote in whole:
        first = quote[:40]
        for i in range(len(lines)):
            if first in _norm(" ".join(lines[i:i + 3])):
                return "elsewhere on the page", f"near line {i + 1}, not {f.get('lines') or 'no lines given'}"
        return "elsewhere on the page", "line not located"
    return "not found", "the page doesn't hold this text on this branch"


def cmd_verify(a):
    d = load(a.file)
    branches = sorted({f.get("branch") for f in d["findings"] if not blank(f.get("branch"))})
    branch = a.branch or (branches[0] if len(branches) == 1 else None)
    if not branch:
        sys.exit("Findings cover several branches: " + ", ".join(branches)
                 + ". Check out one, then pass it with --branch")
    todo = [f for f in d["findings"] if f.get("branch") == branch]
    tally_ = Counter()
    for f in todo:
        verdict, detail = verify_finding(f, a.docs)
        tally_[verdict] += 1
        if verdict != "at the stated lines":
            print(f"{f.get('id')}: {verdict} ({f.get('page')}{': ' + detail if detail else ''})")
    order = ["at the stated lines", "elsewhere on the page", "not found", "page missing", "no quote"]
    print(f"Branch {branch}: {len(todo)} finding(s): " + fmt_counts(tally_, order))
    print("This checks that the quoted text is there. It doesn't check that the finding is right.")
    sys.exit(1 if tally_["not found"] or tally_["page missing"] else 0)


def cmd_status(a):
    d = load(a.file)
    err, _ = validate(d)
    for n, (name, question, _) in PHASES.items():
        probs = phase_problems(d, n)
        if probs:
            print(f"Open phase: {n}. {name}")
            print(f"Open question: {question}")
            print("Still needed before this phase is finished:")
            for x in probs:
                print(f"  - {x}")
            break
    else:
        print("All seven phases meet their exit conditions.")
    if err:
        print(f"\nThe file also has {len(err)} rule error(s). Run: audit.py validate")


def cmd_gate(a):
    d = load(a.file)
    name, question, gate = PHASES[a.phase]
    err, _ = validate(d)
    probs = phase_problems(d, a.phase)
    print(f"Phase {a.phase}: {name}")
    if err:
        print(f"NOT PASSED: {len(err)} rule error(s) in the file. Run: audit.py validate")
        sys.exit(1)
    if probs:
        print("NOT PASSED:")
        for x in probs:
            print(f"  - {x}")
        sys.exit(1)
    msg = "PASSED: exit condition met"
    if gate:
        ap = approved(d, gate)[-1]
        msg += f", gate {gate} approved by {ap.get('by')} on {ap.get('date', 'no date')}"
    print(msg)


def tally(d):
    out = OrderedDict()
    for vid in version_ids(d):
        st = Counter(); ev = Counter()
        for j in d["jobs"]:
            res = (j.get("results") or {}).get(vid)
            if res:
                st[res.get("state", "Unchecked")] += 1
                ev[res.get("evidence", "unchecked")] += 1
        out[vid] = (st, ev)
    stops = Counter(); sev = Counter()
    for j in d["paths"]:
        for s in j.get("stops") or []:
            stops[s.get("state", "Unchecked")] += 1
            sev[s.get("evidence", "unchecked")] += 1
    return out, stops, sev


def fmt_counts(c, order):
    return ", ".join(f"{c[k]} {k}" for k in order if c.get(k)) or "none"


def cmd_count(a):
    d = load(a.file)
    per, stops, sev = tally(d)
    print(f"Readers: {len(d['readers'])}   Paths: {len(d['paths'])}   Jobs: {len(d['jobs'])}")
    for vid, (st, ev) in per.items():
        n = sum(st.values())
        print(f"  {version_label(d, vid)}: {n} jobs: {fmt_counts(st, STATES)}  |  evidence: {fmt_counts(ev, EVIDENCE)}")
        print(f"    finished (Works): {st.get('Works', 0)} of {n}")
    if stops:
        print(f"Stops: {sum(stops.values())}: {fmt_counts(stops, STATES)}  |  evidence: {fmt_counts(sev, EVIDENCE)}")
    by_pri = Counter(r.get("priority") for r in d["outline"])
    if d["outline"]:
        print(f"Outline rows: {len(d['outline'])}: {fmt_counts(by_pri, PRIORITIES)}")
    print(f"Findings: {len(d['findings'])} ({sum(1 for f in d['findings'] if not blank(f.get('issue')))} filed)")
    by_need = Counter(f.get("needs") or "not said" for f in d["findings"])
    if d["findings"]:
        print("  who can close them: " + fmt_counts(by_need, ["none", "fact", "decision", "not said"])
              .replace(" none", " the author alone").replace(" fact", " wait for a fact")
              .replace(" decision", " wait for a decision"))
    print("Quote these numbers. Don't count by eye.")


def questions_md(d, only_open=True):
    lines = []
    qs = [q for q in d["questions"] if not (only_open and not blank(q.get("answer")))]
    for i, q in enumerate(qs, 1):
        lines.append(f"**Q{i} ({q.get('id')}, {q.get('kind', 'fact')})**: {q.get('question')}")
        lines.append(f"- Waits for the answer: {q.get('unblocks')}")
        if not blank(q.get("recommended")):
            lines.append(f"- Recommended answer: {q.get('recommended')}")
        if not blank(q.get("owner")):
            lines.append(f"- Owner: {q.get('owner')}")
        lines.append("")
    return "\n".join(lines) if lines else "No open questions.\n"


def cmd_questions(a):
    print(questions_md(load(a.file)))


def reader_name(d, rid):
    for r in d["readers"]:
        if r.get("id") == rid:
            return r.get("name", rid)
    return rid or ""


def sheet_tabs(d):
    """Return OrderedDict tab name -> (header, rows, dropdowns{col_index: choices})."""
    tabs = OrderedDict()
    readers = " ".join(f"{r.get('name')}: {r.get('done_when')}." for r in d["readers"] if r.get("kind") == "human")
    src = "; ".join(f"{v.get('label', v.get('id'))}: {v.get('branch', '')} at {v.get('commit', '')}"
                    + (f" ({v['note']})" if v.get("note") else "") for v in d["snapshot"].get("versions", []))
    tabs["README"] = (["Term", "Meaning"], [
        ["What this sheet is", f"The outline of the {d.get('product', '')} docs: one row per page, with who it is for, "
                               "its state, its priority and what it waits on. It is a proposal, open for comment."],
        ["Reader", "The person a page is written for. Each reader comes to the docs with a job to finish. " + readers],
        ["Sidebar section", "The four sections of the docs site. Tutorials teach by doing. How-to guides finish one job. "
                            "Reference holds facts to look up. Explanation gives the reasons."],
        ["Group", "How-to guides are grouped by the job someone wants to get done."],
        ["Priority", "Must-have goes in the first draft. Next follows it. Later waits."],
        ["Work status", "Proposed: nobody has agreed it yet. Agreed: it has an owner and a ticket. "
                        "In progress, In review, Published: where the work stands."],
        ["How to propose a change", "Comment on any cell, or add a row at the bottom of the tab with your name in Notes."],
        ["How we use it", "Anyone proposes. We agree the priority and the owner. Agreed rows get an issue and a ticket."],
        ["Sources", src],
    ], {})
    head = ["Sidebar section", "Group", "Page", "Reader", "Today", "Action", "Priority (proposal)", "Work status",
            "Owner", "Target", "Issue", "Question for engineering", "Answer", "Notes"]
    qmap = {q.get("id"): q for q in d["questions"]}
    for vid in version_ids(d):
        rows = []
        for r in d["outline"]:
            if r.get("version") != vid:
                continue
            q = qmap.get(r.get("question"), {})
            action = r.get("action", "") + (f": {r['action_note']}" if r.get("action_note") else "")
            rows.append([r.get("section", ""), r.get("group", ""), r.get("page", ""),
                         r.get("reader_label") or reader_name(d, r.get("reader")),
                         r.get("today", ""), action, r.get("priority", ""), r.get("status", "Proposed"),
                         r.get("owner", ""), r.get("target", ""), r.get("issue", ""),
                         r.get("question_text") or q.get("question", ""),
                         r.get("answer") or q.get("answer", ""), r.get("notes", "")])
        if rows:
            tabs[version_label(d, vid)[:28]] = (head, rows, {6: PRIORITIES, 7: STATUSES})
    for vid in version_ids(d):
        rows = [[r.get("section", ""), r.get("group", ""), r.get("page", ""), r.get("known_problems", ""),
                 r.get("issue", ""), r.get("plan", ""), r.get("notes", "")] for r in d["frozen"] if r.get("version") == vid]
        if rows:
            tabs[(version_label(d, vid) + " (frozen)")[:31]] = (
                ["Sidebar section", "Group", "Page", "Known problems", "Issue", "Plan (proposal)", "Notes"], rows, {})
    tabs["Current pages"] = (
        ["Sidebar section", "Group", "Page", "What the pending change does to it", "Describes", "In the target outline?", "Issue"],
        [[r.get("section", ""), r.get("group", ""), r.get("page", ""), r.get("pending_change", ""),
          r.get("describes", ""), r.get("in_outline", ""), r.get("issue", "")] for r in d["pages_today"]], {})
    tabs["Current questions"] = (
        ["Question or decision", "Page it unblocks", "Answer or decision", "Owner", "Target"],
        [[q.get("question", ""), q.get("unblocks", ""), q.get("answer", ""), q.get("owner", ""), q.get("target", "")]
         for q in d["questions"]], {})
    return tabs


def cmd_sheet(a):
    d = load(a.file)
    err, _ = validate(d)
    if err and not a.force:
        sys.exit(f"{len(err)} rule error(s). Fix them (audit.py validate) or pass --force to build a draft")
    tabs = sheet_tabs(d)
    try:
        if a.csv:
            raise ImportError
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError:
        base = os.path.splitext(a.out)[0]
        for name, (head, rows, _) in tabs.items():
            path = f"{base} - {name}.csv"
            with open(path, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh); w.writerow(head); w.writerows(rows)
            print(f"wrote {path} ({len(rows)} rows)")
        return
    wb = Workbook(); wb.remove(wb.active)
    for name, (head, rows, drops) in tabs.items():
        ws = wb.create_sheet(name)
        ws.append(head)
        for r in rows:
            ws.append(r)
        for c in ws[1]:
            c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="E8E8E8")
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
        for i, h in enumerate(head, 1):
            longest = max([len(str(h))] + [len(str(r[i - 1])) for r in rows] or [10])
            ws.column_dimensions[get_column_letter(i)].width = max(12, min(60, longest + 2))
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, choices in drops.items():
            dv = DataValidation(type="list", formula1='"' + ",".join(choices) + '"', allow_blank=True)
            letter = get_column_letter(col + 1)
            dv.add(f"{letter}2:{letter}{max(len(rows) + 50, 100)}")
            ws.add_data_validation(dv)
        if "(proposal)" in " ".join(head):
            for i, h in enumerate(head, 1):
                if "proposal" in h.lower():
                    for c in ws[get_column_letter(i)][1:]:
                        c.fill = PatternFill("solid", fgColor="FFF8D6")
    wb.save(a.out)
    print(f"wrote {a.out}: " + ", ".join(f"{n} ({len(t[1])})" for n, t in tabs.items()))


def cmd_render(a):
    d = load(a.file)
    os.makedirs(a.out, exist_ok=True)
    vids = version_ids(d)
    L = ["# Jobs", "", "A job is finished when the reader ends with something that works and a way to check it.", "",
         "| Job | Reader | " + " | ".join(version_label(d, v) for v in vids) + " |", "|---|---|" + "---|" * len(vids)]
    for j in d["jobs"]:
        cs = []
        for v in vids:
            r = (j.get("results") or {}).get(v)
            cs.append(f"**{r.get('state')}.** {r.get('reason', '')} `{r.get('evidence', 'unchecked')}`" if r else "")
        L.append(f"| {j.get('job')} | {reader_name(d, j.get('reader'))} | " + " | ".join(cs) + " |")
    per, stops, _ = tally(d)
    L += ["", "## Counts", ""]
    for vid, (st, _) in per.items():
        L.append(f"- {version_label(d, vid)}: {fmt_counts(st, STATES)}. Finished: {st.get('Works', 0)} of {sum(st.values())}.")
    if stops:
        L.append(f"- Stops: {sum(stops.values())}: {fmt_counts(stops, STATES)}.")
    L += ["", "`ran`: someone followed the page. `read`: checked against the product's source.", ""]
    open(os.path.join(a.out, "jobs.md"), "w", encoding="utf-8").write("\n".join(L))

    B = ["# Build order", "", "Each step is named for the job it finishes. No dates until someone sets the capacity.", ""]
    for s in sorted(d["build_order"], key=lambda s: s.get("step", 0)):
        B.append(f"## Step {s.get('step')}: {s.get('name')}")
        B.append(f"Finishes: {s.get('finishes')}")
        B.append("Issues: " + (", ".join(s.get("issues") or []) or "none yet"))
        if not blank(s.get("needs")):
            B.append(f"Needs: {s.get('needs')}")
        B.append("")
    for lane in d["lanes"]["parallel"]:
        B += [f"## In parallel: {lane.get('name')}", "Issues: " + ", ".join(lane.get("issues") or []), ""]
    if d["lanes"]["parked"]:
        B.append("## Parked")
        B += [f"- {x.get('issue')}: {x.get('why')}" for x in d["lanes"]["parked"]] + [""]
    if d["decisions"]:
        B += ["## Decisions", "", "| Decision | Outcome | By | Unblocks |", "|---|---|---|---|"]
        B += [f"| {x.get('decision')} | {x.get('outcome')} | {x.get('by', '')} | {x.get('unblocks', '')} |" for x in d["decisions"]]
        B.append("")
    open(os.path.join(a.out, "build-order.md"), "w", encoding="utf-8").write("\n".join(B))
    open(os.path.join(a.out, "questions.md"), "w", encoding="utf-8").write("# Open questions\n\n" + questions_md(d))
    print(f"wrote jobs.md, build-order.md and questions.md in {a.out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def f(p):
        p.add_argument("--file", default="audit.json", help="path to audit.json (default: ./audit.json)")
        return p
    p = sub.add_parser("init"); p.add_argument("--product", required=True); p.add_argument("--dir", required=True)
    p.set_defaults(fn=cmd_init)
    p = f(sub.add_parser("inventory")); p.add_argument("--docs", required=True)
    p.add_argument("--write", action="store_true", help="add new pages to pages_today"); p.set_defaults(fn=cmd_inventory)
    f(sub.add_parser("validate")).set_defaults(fn=cmd_validate)
    p = f(sub.add_parser("verify")); p.add_argument("--docs", required=True, help="docs source tree, on the branch to check")
    p.add_argument("--branch", help="only findings on this branch (needed when findings cover several)")
    p.set_defaults(fn=cmd_verify)
    f(sub.add_parser("status")).set_defaults(fn=cmd_status)
    p = f(sub.add_parser("gate")); p.add_argument("phase", type=int, choices=list(PHASES)); p.set_defaults(fn=cmd_gate)
    f(sub.add_parser("count")).set_defaults(fn=cmd_count)
    f(sub.add_parser("questions")).set_defaults(fn=cmd_questions)
    p = f(sub.add_parser("sheet")); p.add_argument("--out", default="outline.xlsx")
    p.add_argument("--csv", action="store_true"); p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_sheet)
    p = f(sub.add_parser("render")); p.add_argument("--out", default="."); p.set_defaults(fn=cmd_render)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
