#!/usr/bin/env python3
"""Build the evidence deck (.pptx) from audit.json.

Usage:
  build_deck.py --file audit.json --out evidence.pptx [--author "Name, role"]

The deck is the evidence behind the outline sheet. Its order puts the direction
and the decisions where a reviewer meets them early:

  title, how to read it, where each reader's path stops, readers set aside,
  guidance received, the short version, the test, reader cards, the job tables,
  causes, rules, what to build by reader, build order, issues on the build order,
  open questions, decisions, sources and limits.

Every number on a slide is counted from audit.json. Slides whose data is empty
are left out, and the script says which. Needs python-pptx (pip install python-pptx).

The deck has its own plain 16:9 design. It does not apply an organisation's
template: to use one, build this deck first and move its content onto the
template with a slides tool, checking every slide.
"""
import argparse
import datetime as dt
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit as A  # noqa: E402

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Inches, Pt
except ImportError:
    sys.exit("build_deck.py needs python-pptx. Install it with: pip install python-pptx")

INK, MUTED, PANEL, WHITE, DEEP = "1F2933", "5F6B76", "F1F4F6", "FFFFFF", "0E3B43"
STATE_COLOR = {"Works": "2E7D32", "Interrupted": "C77700", "Missing": "B3261E", "Wrong version": "6A4C93",
               "Unknown": "6B7280", "Not applicable": "9AA3AB", "Unchecked": "9AA3AB"}
ACTION_COLOR = {"New": "0E6E6E", "Rewrite": "C77700", "Keep": "2E7D32", "Link out": "6B7280", "Retire": "B3261E"}
FONT = "Arial"


def rgb(h):
    return RGBColor.from_string(h)


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(13.333), Inches(7.5)
        self.W = self.prs.slide_width / 914400
        self.H = self.prs.slide_height / 914400
        self.M = 0.6
        names = {l.name.lower(): l for l in self.prs.slide_layouts}
        self.blank = names.get("blank") or self.prs.slide_layouts[len(self.prs.slide_layouts) - 1]
        self.n = 0
        self.skipped = []

    # ---- primitives
    def slide(self, title=None, dark=False):
        s = self.prs.slides.add_slide(self.blank)
        for ph in list(s.placeholders):
            ph._element.getparent().remove(ph._element)
        self.n += 1
        if dark:
            bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, self.prs.slide_width, self.prs.slide_height)
            bg.fill.solid(); bg.fill.fore_color.rgb = rgb(DEEP); bg.line.fill.background()
        if title:
            self.text(s, self.M, 0.42, self.W - 2 * self.M, 0.8, title, 30, bold=True,
                      color=WHITE if dark else INK, anchor="m")
        if not dark:
            self.text(s, self.W - self.M - 1, self.H - 0.45, 1, 0.3, str(self.n), 10, color=MUTED, align="r")
        return s

    def text(self, s, x, y, w, h, content, size=14, bold=False, color=INK, align="l", anchor="t", italic=False):
        """content: str, or list of paragraphs; a paragraph is str or list of (text, {bold,color,size,italic})."""
        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.04)
        tf.margin_top = tf.margin_bottom = Inches(0.02)
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        paras = content if isinstance(content, list) else [content]
        for i, para in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            if i:
                p.space_before = Pt(size * 0.35)
            runs = para if isinstance(para, list) else [(para, {})]
            for t, o in runs:
                r = p.add_run()
                r.text = str(t)
                f = r.font
                f.name = FONT; f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold)
                f.italic = o.get("italic", italic); f.color.rgb = rgb(o.get("color", color))
        return box

    def box(self, s, x, y, w, h, fill=PANEL, rounded=True):
        sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                                Inches(x), Inches(y), Inches(w), Inches(h))
        if rounded:
            sh.adjustments[0] = 0.08
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(fill); sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    def chip(self, s, x, y, w, h, label, color, size=11):
        sh = self.box(s, x, y, w, h, fill=color)
        tf = sh.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.06); tf.margin_top = tf.margin_bottom = Inches(0.02)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = label
        r.font.name = FONT; r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = rgb(WHITE)
        return sh

    def legend(self, s, y, states):
        x = self.M
        for st in states:
            self.chip(s, x, y, 1.35, 0.28, st, STATE_COLOR[st], 10)
            x += 1.45

    def table(self, s, x, y, widths, header, rows, size=12, head_fill=DEEP):
        """rows: list of rows; a cell is str or list of runs. Returns the table height used (estimated)."""
        tbl = s.shapes.add_table(len(rows) + 1, len(widths), Inches(x), Inches(y), Inches(sum(widths)),
                                 Inches(0.4 * (len(rows) + 1))).table
        for i, w in enumerate(widths):
            tbl.columns[i].width = Inches(w)
        for r_i, row in enumerate([header] + rows):
            for c_i, cell_val in enumerate(row):
                cell = tbl.cell(r_i, c_i)
                cell.margin_left = cell.margin_right = Inches(0.08)
                cell.margin_top = cell.margin_bottom = Inches(0.05)
                cell.fill.solid()
                cell.fill.fore_color.rgb = rgb(head_fill if r_i == 0 else (WHITE if r_i % 2 else PANEL))
                tf = cell.text_frame; tf.word_wrap = True
                runs = cell_val if isinstance(cell_val, list) else [(cell_val, {})]
                p = tf.paragraphs[0]
                for t, o in runs:
                    r = p.add_run(); r.text = str(t)
                    r.font.name = FONT; r.font.size = Pt(size)
                    r.font.bold = True if r_i == 0 else o.get("bold", False)
                    r.font.color.rgb = rgb(WHITE if r_i == 0 else o.get("color", INK))
        return tbl


def plain(cell):
    return cell if isinstance(cell, str) else "".join(str(t) for t, _ in cell)


def est_lines(text, width_in, size):
    per_line = max(8, int(width_in * 72 / (size * 0.52)))
    return max(1, sum(math.ceil(max(1, len(part)) / per_line) for part in str(text).split("\n")))


def row_height(row, widths, size):
    lines = max(est_lines(plain(c), w - 0.16, size) for c, w in zip(row, widths))
    return lines * size * 1.25 / 72 + 0.12


def paginate(rows, widths, size, avail):
    pages, cur, used = [], [], 0.45
    for row in rows:
        h = row_height(row, widths, size)
        if cur and used + h > avail:
            pages.append(cur); cur, used = [], 0.45
        cur.append(row); used += h
    if cur:
        pages.append(cur)
    if len(pages) > 1 and len(pages[-1]) == 1 and len(pages[-2]) > 3:
        pages[-1].insert(0, pages[-2].pop())
    return pages


def state_runs(cell):
    if not cell:
        return ""
    st = cell.get("state", "Unchecked")
    runs = [(st + ". ", {"bold": True, "color": STATE_COLOR.get(st, INK)}), (cell.get("reason", ""), {})]
    ev = cell.get("evidence")
    if ev and ev != "unchecked":
        runs.append(("  " + ev, {"color": MUTED, "italic": True}))
    return runs


def build(d, out, author=""):
    dk = Deck()
    W, M = dk.W, dk.M
    CW = W - 2 * M
    meta = d.get("deck", {})
    per, stops, sev = A.tally(d)
    vids = A.version_ids(d)

    # 1 title
    s = dk.slide(dark=True)
    dk.text(s, M, 2.3, CW, 1.6, meta.get("title") or f"Rebuilding the {d.get('product', '')} docs", 44, bold=True,
            color=WHITE, anchor="b")
    dk.text(s, M, 4.05, CW, 0.6, meta.get("subtitle") or "Who reads them, where they stop today, what to build",
            20, color="CFE3E6")
    dk.text(s, M, 6.3, CW, 0.4, ", ".join(x for x in [author or meta.get("author", ""),
            d["snapshot"].get("date") or dt.date.today().isoformat()] if x), 14, color="CFE3E6")

    # 2 how to read
    s = dk.slide("How to read this: readers, paths and stops")
    defs = [("A reader", "Someone who arrives with a question, or an agent acting for them."),
            ("A path", "The pages that reader would open, in order, to finish their job."),
            ("A stop", "One page on that path, or one that should be there.")]
    for i, (h, body) in enumerate(defs):
        x = M + i * (CW / 3)
        dk.box(s, x, 1.45, CW / 3 - 0.2, 1.35)
        dk.text(s, x + 0.15, 1.52, CW / 3 - 0.5, 0.4, h, 16, bold=True)
        dk.text(s, x + 0.15, 1.92, CW / 3 - 0.5, 0.85, body, 14, color=MUTED)
    ex = next((j for j in d["paths"] if j.get("stops")), None)
    if ex:
        dk.text(s, M, 3.0, CW, 0.4, [[("One path, as an example:  ", {"bold": True}),
                (f"{A.reader_name(d, ex.get('reader'))}. {ex.get('question')}", {})]], 14)
        st_list = ex["stops"][:5]
        w = CW / len(st_list)
        for i, st in enumerate(st_list):
            x = M + i * w
            dk.chip(s, x, 3.5, w - 0.2, 0.5, f"{i + 1}  {st.get('name', '')}", STATE_COLOR.get(st.get("state"), MUTED), 12)
            dk.text(s, x, 4.05, w - 0.2, 0.9, [[(st.get("state", "") + ". ", {"bold": True}), (st.get("reason", ""), {})]],
                    12, color=MUTED)
    total = sum(stops.values())
    if total:
        items = [(str(total), "stops")] + [(str(stops[k]), k.lower()) for k in A.STATES if stops.get(k)]
        w = min(2.2, CW / len(items))
        for i, (num, lab) in enumerate(items):
            dk.text(s, M + i * w, 5.2, w - 0.1, 0.9, num, 48, bold=True,
                    color=STATE_COLOR.get(lab.capitalize(), INK) if i else INK)
            dk.text(s, M + i * w, 6.1, w - 0.1, 0.4, lab, 14, color=MUTED)

    # 3-4 paths per reader
    def paths_slides(title, readers, note):
        jobs = [j for j in d["paths"] if j.get("stops") and j.get("reader") in {r["id"] for r in readers}]
        if not jobs:
            return False
        per_slide = 5 if len(jobs) % 4 == 1 and len(jobs) > 1 else 4
        for page in range(0, len(jobs), per_slide):
            s = dk.slide(title)
            dk.text(s, M, 1.2, CW, 0.4, note, 12, color=MUTED)
            y = 1.7
            step = 1.3 if len(jobs[page:page + per_slide]) <= 4 else 1.02
            for j in jobs[page:page + per_slide]:
                dk.text(s, M, y, 3.3, 1.15, [[(A.reader_name(d, j.get("reader")), {"bold": True})],
                                              [(j.get("question", ""), {"color": MUTED, "size": 12})]], 14)
                st_list = j["stops"][:6]
                w = (CW - 3.5) / max(len(st_list), 1)
                for i, st in enumerate(st_list):
                    dk.chip(s, M + 3.5 + i * w, y + 0.05, w - 0.12, 0.62, st.get("name", ""),
                            STATE_COLOR.get(st.get("state"), MUTED), 11)
                c = {}
                for st in j["stops"]:
                    c[st.get("state")] = c.get(st.get("state"), 0) + 1
                summ = ", ".join(f"{c[k]} {k.lower()}" for k in A.STATES if c.get(k))
                dk.text(s, M + 3.5, y + 0.72, CW - 3.5, 0.4,
                        [[(summ + ".  ", {"bold": True}), (j.get("ends", ""), {"color": MUTED})]], 12)
                y += step
            dk.legend(s, dk.H - 0.55, [k for k in A.STATES if stops.get(k)])
        return True

    main = [r for r in d["readers"] if not r.get("set_aside")]
    aside = [r for r in d["readers"] if r.get("set_aside")]
    if not paths_slides("Where each main reader's path stops", main,
                        "Each row is one reader's path through the published site."):
        dk.skipped.append("paths (no path has stops)")
    if aside:
        paths_slides("The readers set aside", aside,
                     "The direction on the next slide sets these aside. The issues behind their stops stay open.")

    # 5 guidance
    if d["guidance"]:
        widths = [CW * 0.5, CW * 0.5]
        rows = [[g.get("direction", ""), g.get("implication", "")] for g in d["guidance"]]
        for i, page in enumerate(paginate(rows, widths, 13, dk.H - 2.2)):
            s = dk.slide("Guidance received, and what it changes" + (" (continued)" if i else ""))
            dk.table(s, M, 1.45, widths, ["Request or direction", "Implication for the plan"], page, 13)
    else:
        dk.skipped.append("guidance")

    # 6 short version
    summary = meta.get("summary") or []
    if summary:
        s = dk.slide("The short version")
        y = 1.5
        for i, line in enumerate(summary[:5], 1):
            dk.chip(s, M, y + 0.05, 0.5, 0.5, str(i), DEEP, 16)
            h = max(0.75, est_lines(line, CW - 0.9, 16) * 0.3 + 0.2)
            dk.text(s, M + 0.75, y, CW - 0.9, h, line, 16, anchor="m" if h <= 0.75 else "t")
            y += h + 0.2
    else:
        dk.skipped.append("short version (deck.summary is empty: write up to five sentences)")

    # 7 the test
    s = dk.slide("The test: copy, run, and it works")
    steps = [("Pick a job", "Something a reader arrives with."),
             ("Follow the pages", "In order, to the end, running the commands or checking them against the source."),
             ("Mark where it ends", "With something that works and a way to check it, or in one of the states below.")]
    for i, (h, body) in enumerate(steps):
        x = M + i * (CW / 3)
        dk.chip(s, x, 1.5, 0.5, 0.5, str(i + 1), DEEP, 16)
        dk.text(s, x + 0.65, 1.45, CW / 3 - 0.9, 0.4, h, 16, bold=True)
        dk.text(s, x + 0.65, 1.88, CW / 3 - 0.9, 0.9, body, 14, color=MUTED)
    all_ev = dict(sev)
    for _, (_, ev) in per.items():
        for k, v in ev.items():
            all_ev[k] = all_ev.get(k, 0) + v
    dk.box(s, M, 3.2, CW, 1.7)
    dk.text(s, M + 0.2, 3.3, CW - 0.4, 0.4, "How each claim in this deck was checked", 16, bold=True)
    dk.text(s, M + 0.2, 3.75, CW - 0.4, 1.1, [
        [("ran  ", {"bold": True}), (f"someone followed the page and the output is recorded: {all_ev.get('ran', 0)} cells, "
                                      f"{len(d['runs'])} run records", {})],
        [("read  ", {"bold": True}), (f"checked against the product's source: {all_ev.get('read', 0)} cells", {})],
        [("unchecked  ", {"bold": True}), (f"{all_ev.get('unchecked', 0)} cells", {})]], 14)
    used = [k for k in A.STATES if stops.get(k) or any(st.get(k) for st, _ in per.values())]
    dk.text(s, M, 5.2, CW, 0.4, "States", 16, bold=True)
    dk.legend(s, 5.7, used or A.STATES[:3])

    # 8 reader cards
    groups = [[r for r in d["readers"] if not r.get("set_aside")], [r for r in d["readers"] if r.get("set_aside")]]
    chunks = []
    for g in groups:
        size = 5 if len(g) % 4 == 1 and len(g) > 1 else 4
        chunks += [g[i:i + size] for i in range(0, len(g), size)]
    for grp in chunks:
        s = dk.slide("The readers, and what each must finish" if not grp[0].get("set_aside")
                     else "The readers set aside, for the record")
        w = CW / len(grp)
        for i, r in enumerate(grp):
            x = M + i * w
            dk.box(s, x, 1.45, w - 0.2, 4.75)
            lines = [[(r.get("name", ""), {"bold": True, "size": 16})]]
            if r.get("who"):
                lines.append([(r["who"], {"color": MUTED})])
            for lab, key in (("Arrives with", "arrives_with"), ("Decides or is asked first", "first"),
                             ("Looks up", "looks_up"), ("Done when", "done_when"), ("Stopped today", "stopped_today")):
                if r.get(key):
                    lines.append([(lab + "  ", {"bold": True}), (r[key], {})])
            dk.text(s, x + 0.15, 1.55, w - 0.5, 4.55, lines, 12)
        srcs = {r.get("source") for r in grp}
        note = ("Sketched from the pages and the product's material. No interviews yet, so please correct what is wrong."
                if srcs == {"sketched"} else "Readers marked as interviewed rest on research. The others are sketches.")
        dk.text(s, M, 6.35, CW, 0.4, note, 12, color=MUTED, italic=True)

    # 9 job headline + tables
    if d["jobs"] and vids:
        s = dk.slide("How many jobs the pages finish")
        w = CW / len(vids)
        for i, vid in enumerate(vids):
            st, _ = per[vid]
            n = sum(st.values())
            x = M + i * w
            dk.box(s, x, 1.5, w - 0.25, 3.3)
            dk.text(s, x + 0.2, 1.6, w - 0.6, 0.4, A.version_label(d, vid), 16, bold=True)
            dk.text(s, x + 0.2, 2.05, w - 0.6, 1.2, f"{st.get('Works', 0)} of {n}", 60, bold=True,
                    color=STATE_COLOR["Works"] if st.get("Works") else STATE_COLOR["Missing"])
            dk.text(s, x + 0.2, 3.3, w - 0.6, 0.4, "jobs finish", 14, color=MUTED)
            dk.text(s, x + 0.2, 3.8, w - 0.6, 0.9, A.fmt_counts(st, A.STATES), 14)
        dk.text(s, M, 5.1, CW, 1.2, [
            [("What counts as finished  ", {"bold": True}),
             ("The reader ends with something that works and a way to check it.", {})],
            [("Sources  ", {"bold": True}), ("; ".join(
                f"{v.get('label', v.get('id'))}: {v.get('branch', '')} at {v.get('commit', '')}"
                + (f", {v['note']}" if v.get("note") else "") for v in d["snapshot"]["versions"]), {})]], 13)
        jw = 3.0
        vw = (CW - jw) / len(vids)
        widths = [jw] + [vw] * len(vids)
        for r in d["readers"]:
            rows = [[[(j.get("job", ""), {"bold": True})]] + [state_runs((j.get("results") or {}).get(v)) for v in vids]
                    for j in d["jobs"] if j.get("reader") == r.get("id") and j.get("results")]
            for i, page in enumerate(paginate(rows, widths, 12, dk.H - 2.3)):
                s = dk.slide(f"{r.get('name')}: where each job ends" + (" (continued)" if i else ""))
                dk.table(s, M, 1.45, widths, ["The job"] + [A.version_label(d, v) for v in vids], page, 12)
                dk.text(s, M, dk.H - 0.55, CW - 1.2, 0.3,
                        "ran: someone followed the page.   read: checked against the product's source.", 10, color=MUTED)
    else:
        dk.skipped.append("job tables")

    # 10 causes
    if d["causes"]:
        s = dk.slide(f"{len(d['causes'])} causes behind the broken pages")
        grp = d["causes"][:4]
        cols = 2 if len(grp) > 2 else len(grp)
        w = CW / cols
        for i, c in enumerate(grp):
            x, y = M + (i % cols) * w, 1.45 + (i // cols) * 2.35
            dk.box(s, x, y, w - 0.2, 2.15)
            dk.chip(s, x + 0.15, y + 0.15, 0.45, 0.45, str(i + 1), DEEP, 14)
            dk.text(s, x + 0.75, y + 0.12, w - 1.1, 0.5, c.get("cause", ""), 16, bold=True, anchor="m")
            dk.text(s, x + 0.2, y + 0.72, w - 0.6, 1.35, [[(c.get("effect", ""), {})],
                    [("In the pages: ", {"bold": True}), (c.get("example", ""), {"color": MUTED})]], 13)
        if any(c.get("inherited_by_new_pages") for c in d["causes"]):
            dk.text(s, M, 6.3, CW, 0.4, "New pages inherit these causes, so the proposal is a structure.", 13,
                    color=MUTED, italic=True)
    else:
        dk.skipped.append("causes")

    # 11 rules
    if d["rules"]:
        widths = [CW * 0.42, CW * 0.42, CW * 0.16]
        rows = [[[(r.get("rule", ""), {"bold": True})] + ([("\n" + r["detail"], {})] if r.get("detail") else []),
                 r.get("broken_where", ""), r.get("from", "")] for r in d["rules"]]
        for i, page in enumerate(paginate(rows, widths, 12, dk.H - 2.2)):
            s = dk.slide(f"{len(d['rules'])} rules, and where pages break them" + (" (continued)" if i else ""))
            dk.table(s, M, 1.45, widths, ["The rule", "Where today's pages break it", "Comes from"], page, 12)
    else:
        dk.skipped.append("rules")

    # 12 what to build by reader
    if d["outline"]:
        target = d["outline"][0].get("version")
        by_reader = {}
        for row in d["outline"]:
            if row.get("version") == target:
                by_reader.setdefault(row.get("reader"), []).append(row)
        ids = list(by_reader)
        for page in range(0, len(ids), 4):
            s = dk.slide(f"What to build for {A.version_label(d, target)}, by reader")
            grp = ids[page:page + 4]
            w = CW / len(grp)
            for i, rid in enumerate(grp):
                x = M + i * w
                dk.text(s, x, 1.3, w - 0.2, 0.4, A.reader_name(d, rid), 16, bold=True)
                y = 1.8
                shown = 0
                for row in by_reader[rid]:
                    label = row.get("page", "") + (f"  {row['question']}" if row.get("question") else "")
                    hh = max(0.42, est_lines(label, w - 1.75, 12) * 12 * 1.25 / 72 + 0.16)
                    if y + hh > dk.H - 1.0:
                        break
                    dk.chip(s, x, y + 0.02, 0.85, 0.3, row.get("action", ""), ACTION_COLOR.get(row.get("action"), MUTED), 10)
                    dk.text(s, x + 0.95, y - 0.02, w - 1.2, hh, label, 12,
                            bold=row.get("priority") == "Must-have")
                    y += hh
                    shown += 1
                extra = len(by_reader[rid]) - shown
                if extra > 0:
                    dk.text(s, x, y, w - 0.2, 0.3, f"and {extra} more in the outline sheet", 11, color=MUTED)
            dk.text(s, M, dk.H - 0.55, CW - 1.2, 0.3, "Bold: must-have for the first draft. Q numbers: the page waits "
                    "for that question. The outline sheet has every row.", 10, color=MUTED)
    else:
        dk.skipped.append("what to build (outline is empty)")

    # 13 build order + 14 issues
    steps = sorted(d["build_order"], key=lambda x: x.get("step", 0))
    if steps:
        s = dk.slide("Build order: each step finishes a job")
        w = CW / len(steps)
        for i, st in enumerate(steps):
            x = M + i * w
            dk.box(s, x, 1.6, w - 0.2, 3.3)
            dk.chip(s, x + 0.15, 1.75, 1.0, 0.4, f"Step {st.get('step')}", DEEP, 12)
            dk.text(s, x + 0.15, 2.3, w - 0.5, 0.5, st.get("name", ""), 18, bold=True)
            dk.text(s, x + 0.15, 2.85, w - 0.5, 1.9, st.get("finishes", ""), 13, color=MUTED)
        dk.text(s, M, 5.2, CW, 0.8, meta.get("build_note") or
                "No dates yet: the sizes depend on the open questions.", 13, color=MUTED, italic=True)
        s = dk.slide("The issue plan, step by step")
        lanes = [(f"Step {st.get('step')}  {st.get('name')}", st.get("issues") or []) for st in steps]
        lanes += [(f"In parallel  {l.get('name')}", l.get("issues") or []) for l in d["lanes"]["parallel"]]
        if d["lanes"]["parked"]:
            lanes.append(("Parked", [x.get("issue") for x in d["lanes"]["parked"]]))
        titles = d.get("issue_titles", {})
        cols = min(len(lanes), 4)
        w = CW / cols
        ys = [1.4] * cols
        for i, (name, issues) in enumerate(lanes):
            c = min(range(cols), key=lambda k: ys[k])
            x = M + c * w
            lines = [[(name, {"bold": True, "size": 13})], [(f"{len(issues)} open" if issues else "none yet", {"color": MUTED})]]
            lines += [[(str(ref) + "  ", {"bold": True}), (titles.get(ref, ""), {})] for ref in issues[:10]]
            if len(issues) > 10:
                lines.append([(f"and {len(issues) - 10} more", {"color": MUTED})])
            h = 0.35 + 0.27 * (len(lines))
            dk.box(s, x, ys[c], w - 0.2, h)
            dk.text(s, x + 0.12, ys[c] + 0.08, w - 0.45, h - 0.1, lines, 11)
            ys[c] += h + 0.2
    else:
        dk.skipped.append("build order")

    # 15 questions
    open_q = [q for q in d["questions"] if A.blank(q.get("answer"))]
    if open_q:
        widths = [0.6, CW * 0.55, CW * 0.45 - 0.6]
        rows = [[q.get("id", ""), [(q.get("question", ""), {"bold": True})], q.get("unblocks", "")] for q in open_q]
        for i, page in enumerate(paginate(rows, widths, 13, dk.H - 2.2)):
            s = dk.slide(f"{len(open_q)} open questions" + (" (continued)" if i else ""))
            dk.table(s, M, 1.45, widths, ["", "Question or decision", "What waits for it"], page, 13)

    # 16 decisions
    if d["decisions"]:
        widths = [CW * 0.36, CW * 0.36, CW * 0.28]
        rows = [[[(x.get("decision", ""), {"bold": True})], x.get("outcome", ""), x.get("unblocks", "")] for x in d["decisions"]]
        for i, page in enumerate(paginate(rows, widths, 13, dk.H - 2.2)):
            s = dk.slide("Decisions made" + (" (continued)" if i else ""))
            dk.table(s, M, 1.45, widths, ["Decision", "Outcome", "Unblocks"], page, 13)
    else:
        dk.skipped.append("decisions")

    # 17 limits
    if d["limits"]:
        s = dk.slide("What this plan can't claim")
        dk.text(s, M, 1.5, CW, 4.6, [[("•  " + l, {})] for l in d["limits"][:8]], 15)
    else:
        dk.skipped.append("limits")

    dk.prs.save(out)
    return dk


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", default="audit.json")
    ap.add_argument("--out", default="evidence.pptx")
    ap.add_argument("--author", default="")
    ap.add_argument("--force", action="store_true", help="build even if audit.json has rule errors")
    a = ap.parse_args()
    d = A.load(a.file)
    err, _ = A.validate(d)
    if err and not a.force:
        sys.exit(f"{len(err)} rule error(s) in {a.file}. Fix them (audit.py validate) or pass --force for a draft")
    dk = build(d, a.out, a.author)
    print(f"wrote {a.out}: {dk.n} slides")
    for x in dk.skipped:
        print(f"  left out: {x}")
    print("Open it and check every slide before sharing. Text that overflows a box needs shorter wording in audit.json.")


if __name__ == "__main__":
    main()
