"""Test documents for the Word verification items V2-V7 (spec 09 §9.4), and measurement of the
PDFs that Microsoft Word exports from them.

Two commands::

    python examples/word_checks.py write [SPEC_DIR] [--out examples/out/word-checks]
    python examples/word_checks.py measure ITEM PDF [--json]

``write`` writes one or more ``.docx`` per item, and a ``README.md`` saying what to measure in
each, to ``examples/out/word-checks/``.  ``SPEC_DIR`` (default ``../clinify-cleanroom-spec`` or
``$CLINIFY_SPEC_DIR``) is needed only for V6, which uses the ``demog`` case data.

``measure`` reads a PDF that Word exported from one of those documents ("Save As PDF") and
reports what can be measured automatically, in the style of ``geometry.py compare``.  ``ITEM`` is
the document's file name without ``.docx`` (for example ``v3_header_leading``).  The exit status is
0 when every automatic check passes, 1 otherwise; items whose result is a recording rather than a
pass/fail (where Word divides a long group) exit 0 and print the values.

Words come from ``pdftotext -bbox`` and rules from the page content streams (both via
``geometry.py``).  Positions are in points from the top left of the page.

The ``r1_rule_*`` documents are not part of 09 §9.4: they are a diagnostic for the question about
rule positions in Word (QUESTIONS.md Q-9).  Each writes the same table with its between-row rules
on a different side of the row boundary.  Since Q-9 (spec Q22) the writer produces
``r1_rule_c_both`` (both sides); ``r1_rule_a_bottom`` is the earlier one-sided markup, kept as the
control.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import pathlib
import re
import statistics
import sys
import zipfile
import xml.etree.ElementTree as ET
from typing import Optional

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE.parent / "tests"), str(HERE)]

import clinify  # noqa: E402
from clinify import Look, PageSetup, Rule, clindoc, clintable  # noqa: E402

import geometry as G  # noqa: E402

DEFAULT_OUT = HERE / "out" / "word-checks"
LINE = 10.25  # pt: single-spaced Courier New 9 pt line in Word (05 §5.4)
TOL = 0.5  # pt (09 §9.4)
LEADING_TOL = 0.25  # pt (V3)

# Offsets of text from the header/footer distances, measured in the reference PDFs (05 §5.10):
# title line 1 top 35.28 with a 35.25 pt header distance; footnote text 549.98 and its rule
# 548.98 with a 35.25 pt footer distance on a 595.30 pt page (one footnote line).
TITLE_OFFSET = 35.28 - 35.25
FOOT_TEXT_OFFSET = 549.98 - (11906 / 20 - 35.25 - LINE)


def _frame(columns):
    from docx_util import frame

    return frame(columns)


# ---------------------------------------------------------------------------
# V2: Word-driven pagination (clin_auto_page)

V2_LONG = 16  # number of the long group
V2_LONG_ROWS = 80


def v2_groups():
    """[(group number, rows)]: 30 groups of 3-8 rows and group 16 of 80 rows."""
    out = []
    k = 0
    for g in range(1, 32):
        if g == V2_LONG:
            out.append((g, V2_LONG_ROWS))
        else:
            out.append((g, 3 + (k * 5) % 6))
            k += 1
    return out


def v2_rowid(g: int, r: int) -> str:
    return "G%02d-%03d" % (g, r)


def build_v2():
    sect, grp, row, text = [], [], [], []
    for g, n in v2_groups():
        for r in range(1, n + 1):
            rid = v2_rowid(g, r)
            sect.append("Section-A")
            grp.append("G%02d" % g)
            row.append(rid)
            text.append("first %s\nsecond %s" % (rid, rid))
    df = _frame({"sect": sect, "grp": grp, "row": row, "text": text})
    return (
        clintable(df)
        .clin_group_by("sect")
        .clin_auto_page("grp", drop=True)
        .clin_column_headers(row=["Rows", "Row-id"], text=["Rows", "Row-text"])
        .clin_col_widths(row=.3)
        .clin_add_titles([("V2 clin_auto_page", "Page {PAGE} of {NUMPAGES}")])
        .clin_add_footnotes(["30 groups of 3-8 rows; group G16 has 80 rows"])
    )


def measure_v2(data: dict) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    sizes = dict(v2_groups())
    rid_re = re.compile(r"^G(\d\d)-(\d\d\d)$")
    seen: dict = {}
    for n, page in enumerate(data["pages"], start=1):
        words = [w[0] for w in page["words"]]
        for must in ("Section-A", "Row-id", "Row-text", "Rows"):
            if must not in words:
                errors.append("page %d: header or group label word %r missing" % (n, must))
        ids = [w for w in words if rid_re.match(w)]
        if not ids:
            errors.append("page %d: no rows" % n)
            continue
        for rid in ids:
            seen.setdefault(rid, set()).add(n)
        counts = {rid: ids.count(rid) for rid in set(ids)}
        for rid, k in sorted(counts.items()):
            if k != 3:
                errors.append("page %d: row %s shows %d of its 3 pieces (id, 2 lines): row divided" % (n, rid, k))
        first = min(ids, key=lambda rid: next(i for i, w in enumerate(words) if w == rid))
        g, r = (int(v) for v in rid_re.match(first).groups())
        last = ids[-1]
        notes.append("page %d: rows %s .. %s" % (n, first, last))
        if n > 1 and r != 1:
            if g == V2_LONG:
                notes.append("page %d: starts inside the long group G%02d at row %d" % (n, g, r))
            else:
                errors.append("page %d: starts at %s, inside group G%02d (not a group boundary)" % (n, first, g))
    for rid, pages in sorted(seen.items()):
        if len(pages) > 1:
            errors.append("row %s appears on pages %s: row divided" % (rid, sorted(pages)))
    total = sum(sizes.values())
    if len(seen) != total:
        errors.append("%d of %d rows found" % (len(seen), total))
    return errors, notes


# ---------------------------------------------------------------------------
# V3: header_leading

V3_LEADINGS = (0.8, 1.0, 1.2)


def v3_token(f: float, k: str) -> str:
    return "L%02d%s" % (round(f * 10), k)


def build_v3():
    tables = []
    for f in V3_LEADINGS:
        df = _frame({"a": ["body"], "b": ["leading %.1f" % f]})
        label = "\n".join(v3_token(f, k) for k in "abc")
        tables.append(
            clintable(df)
            .clin_column_headers(a=label, b="Single")
            .clin_row_height(header_leading=f)
        )
    return clindoc(tables).clin_add_titles([("V3 header_leading 0.8 / 1.0 / 1.2 (one per page)", "Page {PAGE} of {NUMPAGES}")])


def measure_v3(data: dict) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    found = {}
    for page in data["pages"]:
        tops = {w[0]: w[2] for w in page["words"]}
        for f in V3_LEADINGS:
            toks = [v3_token(f, k) for k in "abc"]
            if all(t in tops for t in toks):
                found[f] = [tops[t] for t in toks]
    if set(found) != set(V3_LEADINGS):
        return ["header labels not found for leading %s" % sorted(set(V3_LEADINGS) - set(found))], notes
    single = statistics.mean([found[1.0][1] - found[1.0][0], found[1.0][2] - found[1.0][1]])
    notes.append("single-spaced distance (leading 1.0): %.2f pt (05 §5.4 expects %.2f)" % (single, LINE))
    for f in V3_LEADINGS:
        a, b, c = found[f]
        for d in (b - a, c - b):
            exp = f * single
            line = "leading %.1f: baseline distance %.2f pt, expected %.2f (%.1f x %.2f)" % (f, d, exp, f, single)
            if abs(d - exp) > LEADING_TOL:
                errors.append(line + ": differs by %.2f" % (d - exp))
            else:
                notes.append(line)
    return errors, notes


# ---------------------------------------------------------------------------
# V4: header and footer tables without a trailing paragraph

V4_PAGE = PageSetup()  # US Letter landscape, header and footer 720 twips (36 pt)
V4_TITLES = [("V4-title-1", "Page {PAGE} of {NUMPAGES}"), "V4-title-2", "V4-title-3"]
V4_FOOTNOTES = ["V4-foot-1", "V4-foot-2"]


def build_v4():
    df = _frame({"a": ["x%d" % i for i in range(5)], "b": ["y"] * 5})
    return clintable(df).clin_add_titles(V4_TITLES).clin_add_footnotes(V4_FOOTNOTES)


def measure_v4(data: dict) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    page = data["pages"][0]
    h = page["height"]
    tops = {w[0]: w[2] for w in page["words"]}
    header, footer = V4_PAGE.header / 20, V4_PAGE.footer / 20
    expect = {
        "V4-title-1": header + TITLE_OFFSET,
        "V4-title-2": header + TITLE_OFFSET + LINE,
        "V4-title-3": header + TITLE_OFFSET + 2 * LINE,
        "V4-foot-2": h - footer - LINE + FOOT_TEXT_OFFSET,
        "V4-foot-1": h - footer - 2 * LINE + FOOT_TEXT_OFFSET,
    }
    for word, exp in expect.items():
        got = tops.get(word)
        if got is None:
            errors.append("%s not found" % word)
            continue
        line = "%s top %.2f, expected %.2f" % (word, got, exp)
        (errors.append(line + " (differs by %.2f)" % (got - exp)) if abs(got - exp) > TOL else notes.append(line))
    rules = [r for r in G.merge_rules(page["rules"]) if r[1] > h / 2]
    if rules:
        r = rules[0]
        exp = expect["V4-foot-1"] - 1.0
        line = "footnote rule top %.2f, expected %.2f" % (r[1], exp)
        (errors.append(line + " (differs by %.2f)" % (r[1] - exp)) if abs(r[1] - exp) > TOL else notes.append(line))
    else:
        errors.append("footnote rule not found")
    notes.append("not measurable here: whether Word showed a repair prompt on opening (record by hand)")
    return errors, notes


# ---------------------------------------------------------------------------
# V5: rule widths and styles

V5_WIDTHS = (0.25, 1, 6, 12)
V5_STYLES = ("solid", "double", "dotted", "dashed")


def v5_token(style: str, width: float) -> str:
    return "%s-%s" % (style, ("%g" % width).replace(".", "p"))


def build_v5():
    tables = []
    for style in V5_STYLES:
        for width in V5_WIDTHS:
            rule = Rule(width, "#000000", style)
            df = _frame({"a": ["body-1", "body-2", "body-3"], "b": ["", "", ""]})
            tables.append(
                clintable(df)
                .clin_column_headers(a="V5", b=v5_token(style, width))
                .clin_rules(above_header=rule, under_header=rule, end_of_body=rule)
            )
    return clindoc(tables).clin_add_titles(["V5 rule widths and styles (one per page)"]).clin_rules(above_footnotes=None)


def measure_v5(data: dict) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    tokens = {v5_token(s, w): (s, w) for s in V5_STYLES for w in V5_WIDTHS}
    for n, page in enumerate(data["pages"], start=1):
        words = page["words"]
        tok = next((w[0] for w in words if w[0] in tokens), None)
        if tok is None:
            continue
        style, width = tokens[tok]
        tops = {w[0]: w for w in words}
        head, b1, b3 = tops["V5"], tops["body-1"], tops["body-3"]
        bands = {
            "above header": (head[2] - 30, head[2]),
            "under header": (head[4], b1[2]),
            "end of body": (b3[4], b3[4] + 30),
        }
        for name, (lo, hi) in bands.items():
            pieces = [r for r in page["rules"] if r[3] > lo - 0.01 and r[1] < hi + 0.01]
            if not pieces:
                errors.append("page %d %s %s: no rule found %s" % (n, style, width, name))
                continue
            bars = G.merge_rules(pieces, gap=3.0)  # dotted and dashed pieces join into bars
            lines = sorted({(round(b[1], 2), round(b[3], 2)) for b in bars})
            desc = ", ".join("%.2f thick at %.2f" % (bot - top, top) for top, bot in lines)
            line = "page %d: %s %g pt, %s: %d piece(s); line(s) %s" % (n, style, width, name, len(pieces), desc)
            thick = [bot - top for top, bot in lines]
            if style in ("solid", "dotted", "dashed") and (len(lines) != 1 or abs(thick[0] - width) > 0.25):
                errors.append(line + "; expected one line %g pt thick" % width)
            else:
                notes.append(line)
    for n, dashes in enumerate(data.get("dashes", []), start=1):
        if dashes:
            notes.append("page %d: dash patterns set in the content stream: %s" % (n, "; ".join(dashes)))
    notes.append("double rules are recorded, not judged: compare the lines' thickness and gap with %s pt by hand" % (V5_WIDTHS,))
    notes.append("dotted and dashed rules: many pieces, or a dash pattern on the page, show that Word drew "
                 "dots or dashes; one piece and no pattern means a solid line")
    return errors, notes


def dash_patterns(pdf: pathlib.Path) -> list[list[str]]:
    """Per page, the distinct non-empty dash patterns (operator ``d``) of the page's content stream."""
    from pypdf import PdfReader
    from pypdf.generic import ContentStream

    reader = PdfReader(str(pdf))
    out = []
    for page in reader.pages:
        found = []
        content = page.get_contents()
        if content is not None:
            for operands, op in ContentStream(content, reader).operations:
                if op in (b"d", "d") and operands and len(operands[0]) > 0:
                    pat = "[%s] %s" % (" ".join("%g" % float(v) for v in operands[0]), operands[1])
                    if pat not in found:
                        found.append(pat)
        out.append(found)
    return out


# ---------------------------------------------------------------------------
# V6: space above padded rows (Q17; closed by Q23: exactly `size`)

V6_SIZE = 9.0  # demog: clin_group_pad(size=9)


def _body_lines(page: dict, below: float, above: float) -> dict:
    """{line top: words} of the words whose tops lie between ``below`` and ``above``."""
    lines: dict = {}
    for w in page["words"]:
        if below < w[2] < above:
            key = next((k for k in lines if abs(k - w[2]) < G.LINE_GAP), w[2])
            lines.setdefault(key, []).append(w)
    return lines


def measure_v6(data: dict) -> tuple[list[str], list[str]]:
    """Body line tops of demog and the space above the padded rows: exactly `size` since Q23."""
    errors, notes = [], []
    page = data["pages"][0]
    rules = [r for r in G.merge_rules(page["rules"]) if r[4].lower() == "#666666"]
    if len(rules) < 2:
        return ["header rules not found"], notes
    header_rule = rules[1]
    foot = min((r[1] for r in G.merge_rules(page["rules"]) if r[1] > 400), default=1e9)
    lines = _body_lines(page, header_rule[3], foot)
    tops = sorted(lines)
    if len(tops) < 3:
        return ["body lines not found"], notes
    notes.append("header rule %.2f-%.2f; first body line top %.2f (%.2f below the rule's bottom)" % (
        header_rule[1], header_rule[3], tops[0], tops[0] - header_rule[3]))
    gaps = [b - a for a, b in zip(tops, tops[1:])]
    plain = statistics.median(gaps)
    notes.append("unpadded line pitch (median): %.2f pt" % plain)
    padded = 0
    for a, b in zip(tops, tops[1:]):
        if b - a > plain + 2:
            padded += 1
            extra = b - a - plain
            line = "padded row at %.2f (%s ...): %.2f pt above the unpadded pitch, expected %.2f (size)" % (
                b, " ".join(w[0] for w in sorted(lines[b], key=lambda w: w[1])[:3]), extra, V6_SIZE)
            (errors.append(line + "; differs by %.2f" % (extra - V6_SIZE)) if abs(extra - V6_SIZE) > TOL
             else notes.append(line))
    if padded != 3:
        errors.append("%d padded rows found, demog has 3" % padded)
    notes.append("the reference shows about 14 pt (size + 5); the library follows Word (Q23, 05 §5.5.4)")
    return errors, notes


# ---------------------------------------------------------------------------
# V7: rules on the bottom outer edge of a table (06 §6.6, design-rationale §4)

V7_TITLES = [("V7-title-1", "Page {PAGE} of {NUMPAGES}"), "V7-title-2", "V7-title-3"]
V7_ROWS = 5
V7_EXACT = 14.0  # pt, body row height of the second table (exact, like `alt`)


def v7_token(t: int, r: int) -> str:
    return "T%dR%d" % (t, r)


def build_v7():
    tables = []
    for t, height in ((1, None), (2, V7_EXACT)):
        df = _frame({"a": [v7_token(t, r) for r in range(1, V7_ROWS + 1)], "b": ["body"] * V7_ROWS})
        ct = (
            clintable(df)
            .clin_column_headers(a="V7-table-%d" % t, b="Column")
            .clin_rules(end_of_body=Rule(1))
        )
        if height is not None:
            ct = ct.clin_row_height(body=height, rule="exact")
        tables.append(ct)
    return (
        clindoc(tables)
        .clin_add_titles(V7_TITLES)
        .clin_add_footnotes(["V7: under_titles and end_of_body set to Rule(1); no caption"])
        .clin_rules(under_titles=Rule(1))
    )


def _next_rule(rules: list, after: float) -> Optional[tuple]:
    below = [r for r in rules if r[1] > after]
    return min(below, key=lambda r: r[1]) if below else None


def _q11(exact: bool, row_bottom: float, rule: tuple) -> tuple[float, str]:
    """Expected top of a rule on a table's bottom outer edge (QUESTIONS.md Q-11, spec Q24).

    Auto row heights: the row boundary. Exact row heights: Word draws the rule about its own
    thickness above the boundary, and the writer does not compensate (Q-11), so the expected top
    is the row boundary minus the rule's measured thickness.
    """
    if not exact:
        return row_bottom, "expected at the row boundary (auto rows)"
    thick = rule[3] - rule[1]
    return row_bottom - thick, "expected at the row boundary %.2f - rule thickness %.2f (exact rows, Q-11)" % (
        row_bottom, thick)


def _outer_edge(name: str, tops: list[float], rules: list, errors: list, notes: list,
                exact: bool = False) -> None:
    """The rule below the last of the uniform rows with line tops ``tops`` against row top + height.

    The row height is the measured pitch of the rows (median distance between successive line
    tops); the last row ends one pitch below its own line top. With ``exact`` (exact row heights)
    the expected rule top is that boundary minus the rule's thickness (Q-11).
    """
    if len(tops) < 3:
        errors.append("%s: rows not found" % name)
        return
    pitch = statistics.median([b - a for a, b in zip(tops, tops[1:])])
    bottom = tops[-1] + pitch
    r = _next_rule(rules, tops[-1])
    if r is None:
        errors.append("%s: no rule below the last row (line top %.2f)" % (name, tops[-1]))
        return
    exp, why = _q11(exact, bottom, r)
    line = "%s: rule top %.2f (%.2f thick, %s), expected %.2f (last row line top %.2f + row pitch %.2f; %s)" % (
        name, r[1], r[3] - r[1], r[4], exp, tops[-1], pitch, why)
    (errors.append(line + "; differs by %.2f" % (r[1] - exp)) if abs(r[1] - exp) > TOL else notes.append(line))


def measure_v7(data: dict) -> tuple[list[str], list[str]]:
    """Each bottom-outer-edge rule's top against the bottom of the last row (row top + its height)."""
    errors, notes = [], []
    seen = set()
    for n, page in enumerate(data["pages"], start=1):
        tops = {w[0]: w[2] for w in page["words"]}
        rules = G.merge_rules(page["rules"])
        titles = [tops.get(w) for w in ("V7-title-1", "V7-title-2", "V7-title-3")]
        if None in titles:
            errors.append("page %d: title lines not found" % n)
        else:
            _outer_edge("page %d under_titles" % n, titles, rules, errors, notes)
        for t in (1, 2):
            body = [tops.get(v7_token(t, r)) for r in range(1, V7_ROWS + 1)]
            if None in body:
                continue
            seen.add(t)
            # the first body row carries rule_to_body above its text, so the pitch is taken from rows 2..
            # table 2: recorded only (text in an exact row need not sit at its top); judged below
            _outer_edge("page %d end_of_body (table %d, %s rows)" % (n, t, "auto" if t == 1 else "exact %g pt, from the text" % V7_EXACT),
                        body[1:], rules, errors if t == 1 else notes, notes, exact=(t == 2))
            if t == 2:
                pitch = statistics.median([b - a for a, b in zip(body[1:], body[2:])])
                line = "page %d table 2: body row pitch %.2f, expected %.2f (exact)" % (n, pitch, V7_EXACT)
                (errors.append(line) if abs(pitch - V7_EXACT) > TOL else notes.append(line))
                # Exact rows: the text need not sit at the row top, so the row bottom is also taken
                # from the layout: the first body row starts at the bottom of the under-header rule
                # (05 §5.5.2) and each row is exactly V7_EXACT tall.
                grey = [r for r in rules if r[4].lower() == "#666666" and r[3] <= body[0]]
                end = _next_rule(rules, body[-1])
                if grey and end is not None:
                    start = max(grey, key=lambda r: r[1])[3]
                    exp, why = _q11(True, start + V7_ROWS * V7_EXACT, end)
                    line = ("page %d end_of_body (table 2, from the layout): rule top %.2f, expected %.2f "
                            "(row boundary = under-header rule bottom %.2f + %d x %g; %s)"
                            % (n, end[1], exp, start, V7_ROWS, V7_EXACT, why))
                    (errors.append(line + "; differs by %.2f" % (end[1] - exp)) if abs(end[1] - exp) > TOL
                     else notes.append(line))
                else:
                    errors.append("page %d table 2: under-header rule or end-of-body rule not found" % n)
    for t in (1, 2):
        if t not in seen:
            errors.append("table %d not found" % t)
    notes.append("Q-11 (spec Q24): on a table with exact row heights Word draws the bottom-edge rule about its "
                 "own thickness above the row boundary and the writer does not compensate; auto rows and "
                 "the title rule are expected at the row boundary")
    return errors, notes


# ---------------------------------------------------------------------------
# R1: rule placement diagnostic (QUESTIONS.md Q-9)

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def build_r1():
    df = _frame({
        "grp": ["Subject-0001"] * 4,
        "arm": ["Placebo", "Placebo", "Placebo", "Placebo"],
        "term": ["Headache", "Nausea", "Rash", "Cough"],
        "start": ["2014-01-02"] * 4, "end": ["2014-01-09"] * 4, "sev": ["MILD"] * 4,
    })
    return (
        clintable(df)
        .clin_group_by("grp")
        .clin_column_headers(arm=["Treatment", "Arm"], term=["Adverse", "Term"], start=["Dates", "Start"],
                             end=["Dates", "End"], sev="Severity")
        .clin_add_titles(["R1 rule placement"])
    )


def _cells(tr):
    """(cell, first grid column, span) of a row."""
    col = 0
    for tc in tr.findall(W + "tc"):
        gs = tc.find(f"{W}tcPr/{W}gridSpan")
        span = int(gs.get(W + "val")) if gs is not None else 1
        yield tc, col, span
        col += span


_TCPR_BEFORE_BORDERS = {W + "tcW", W + "gridSpan", W + "hMerge", W + "vMerge", W + "cnfStyle"}


def _borders(tcpr, create: bool):
    b = tcpr.find(W + "tcBorders")
    if b is None and create:
        b = ET.Element(W + "tcBorders")
        idx = sum(1 for ch in tcpr if ch.tag in _TCPR_BEFORE_BORDERS)
        tcpr.insert(idx, b)
    return b


def rule_sides(document_xml: bytes, side: str) -> bytes:
    """Rewrite each between-row rule of every table onto ``side`` of the row boundary.

    ``side`` is ``"bottom"`` (the upper row only: 06 §6.6 as written, the markup before Q-9),
    ``"top"`` (the cells beneath only, over the same columns) or ``"both"`` (the writer's markup
    since Q-9).  A rule is between rows when it is the bottom border of a row that has a row beneath
    it in the same table.
    """
    if side not in ("bottom", "top", "both"):
        raise ValueError(side)
    ET.register_namespace("w", W[1:-1])
    ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
    root = ET.fromstring(document_xml)
    for tbl in root.iter(W + "tbl"):
        rows = tbl.findall(W + "tr")
        for upper, lower in zip(rows, rows[1:]):
            ruled = []
            for tc, c0, span in _cells(upper):
                b = tc.find(f"{W}tcPr/{W}tcBorders")
                bottom = b.find(W + "bottom") if b is not None else None
                if bottom is not None:
                    ruled.append((c0, c0 + span, tc, bottom))
            if not ruled:
                continue
            for tc, c0, span in _cells(lower):
                over = [bottom for a, z, _, bottom in ruled if a <= c0 and c0 + span <= z]
                if not over:
                    continue
                b = _borders(tc.find(W + "tcPr"), True)
                top = b.find(W + "top")
                if side == "bottom":
                    if top is not None and top.attrib == over[0].attrib:
                        b.remove(top)
                elif top is None:
                    b.insert(0, ET.Element(W + "top", dict(over[0].attrib)))
                if len(b) == 0:
                    tc.find(W + "tcPr").remove(b)
            if side == "top":
                for _, _, tc, bottom in ruled:
                    b = tc.find(f"{W}tcPr/{W}tcBorders")
                    b.remove(bottom)
                    if len(b) == 0:
                        tc.find(W + "tcPr").remove(b)
    return b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + ET.tostring(root)


def rewrite_docx(path: pathlib.Path, side: str) -> None:
    src = path.read_bytes()
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(src)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "word/document.xml":
                data = rule_sides(data, side)
            zout.writestr(info, data)
    path.write_bytes(out.getvalue())


def measure_r1(data: dict) -> tuple[list[str], list[str]]:
    """Each rule's top against the text above it: reference = lines x 10.25 + the cell's bottom margin."""
    errors, notes = [], []
    page = data["pages"][0]
    tops = {w[0]: w[2] for w in page["words"]}
    rules = G.merge_rules(page["rules"])
    # (rule found under the word, expected distance from the word's top to the rule top, reference 05 §5.10)
    checks = [("Subject-0001", LINE + 5, "label rule (row 1 of the table)"),
              ("Treatment", LINE + 5, "under-spanner rule (row 2)"),
              ("Arm", LINE + 9, "under-header rule (row 3)")]
    for word, dist, name in checks:
        if word not in tops:
            errors.append("%s not found" % word)
            continue
        exp = tops[word] + dist
        below = [r for r in rules if r[1] > tops[word]]
        if not below:
            errors.append("%s: no rule below %r" % (name, word))
            continue
        r = min(below, key=lambda r: r[1])
        nxt = min((t for t in tops.values() if t > r[3] + 0.1), default=None)
        line = "%s: top %.2f (%s), expected %.2f from the text above; next text %.2f below the rule's bottom" % (
            name, r[1], r[4], exp, (nxt - r[3]) if nxt is not None else float("nan"))
        (errors.append(line + "; differs by %.2f" % (r[1] - exp)) if abs(r[1] - exp) > TOL else notes.append(line))
    return errors, notes


# ---------------------------------------------------------------------------
# items, README and commands

ITEMS = {
    "v2_auto_page": ("V2", measure_v2, """\
`clin_auto_page` with 30 groups of 3-8 rows and group G16 of 80 rows (rows `G16-001`..`G16-080`);
every row has two lines. A group label row ("Section-A") and a two-row header precede the body.
In Word: open (no repair prompt), export to PDF, then `measure v2_auto_page <pdf>`. It checks that
every page except those inside G16 starts at a group's first row (`Gnn-001`), that the label and
header rows repeat on every page, and that no row is divided between pages; it lists each page's
first and last row, which records where Word divides G16."""),
    "v3_header_leading": ("V3", measure_v3, """\
Three pages, one table each, with three-line header labels at `header_leading` 0.8, 1.0 and 1.2
(tokens `L08a/b/c`, `L10a/b/c`, `L12a/b/c`). `measure` reports the distance between successive
lines of each label and checks it is 0.8, 1.0 and 1.2 x the single-spaced distance (taken from the
1.0 page) within 0.25 pt."""),
    "v4_header_footer": ("V4", measure_v4, """\
US Letter landscape, Word's default margins and header/footer distances (36 pt). Three title lines
in the page header, two footnote lines in the page footer, both written as tables with no
paragraph after them. By hand: record whether Word shows a repair prompt on opening, and in the
header/footer editing view whether Word added an empty paragraph under either table. `measure`
checks the title line tops against the header distance and the footnote line and rule tops
against the footer distance (offsets from the reference PDFs); an added paragraph or space would
move them."""),
    "v5_rule_widths": ("V5", measure_v5, """\
Sixteen pages: rules of width 0.25, 1, 6 and 12 pt in the styles solid, double, dotted and dashed,
one combination per page (named in the header, e.g. `dotted-0p25`), each drawn above the header
(a top border), under the header and at the end of the body (bottom borders). Look at each page,
and run `measure`: it reports the thickness of the lines drawn at each position and checks that
solid, dotted and dashed rules are drawn at their width (±0.25 pt). Double rules are listed for a
judgement by hand."""),
    "v6_demog": ("V6", measure_v6, """\
V6 is closed (09 §9.4; Q23): a padded row gets exactly `size`. This is the `demog` case as the
writer now writes it (top cell margin 180 twips, 9 pt, on the three padded rows). `measure` lists
the body line tops and checks that each padded row takes 9 pt (±0.5) more than the unpadded pitch,
as Word did in run 3 for `v6_demog_base0`. The reference shows about 14 pt; that difference is
expected (05 §5.5.4) and allowed for by `geometry.py compare`."""),
    "v7_bottom_edge": ("V7", measure_v7, """\
Rules on the bottom outer edge of a table, which no case draws (09 §9.4 V7). Two pages: three title
lines with `under_titles = Rule(1)` (the bottom border of the last title row, in the page header),
and on each page a five-row table with `end_of_body = Rule(1)` and no caption (the bottom border of
the last body row, with no row beneath). Table 1 (`T1R1`..`T1R5`) has auto row heights; table 2
(`T2R1`..`T2R5`) has exact 14 pt body rows, so its rows are taller than their text. `measure` checks
each rule's top within 0.5 pt of its expected position and reports the offset. The row boundary is,
for the titles and table 1, the last row's line top + the measured row pitch; for table 2, the bottom
of the under-header rule (where the first body row starts) + 5 x 14 pt (the line-based value is
listed too, for the record). V7 is closed by QUESTIONS.md Q-11 (spec Q24): with auto row heights
(titles, table 1) the rule's top is expected at the row boundary; with exact row heights (table 2)
Word draws it about its own thickness higher, which the writer leaves as it is, so the expected top
is the row boundary minus the rule's measured thickness. Each line says which expectation applied."""),
    "r1_rule_a_bottom": ("R1", measure_r1, """\
Not a 09 §9.4 item: the diagnostic for QUESTIONS.md Q-9 (rules drawn higher in Word). A group label
row, a two-row header with a spanner rule and four body rows, laid out like `listing`. Variant A is
the markup of 06 §6.6 as written (each rule between two rows is the bottom border of the upper
row), which the writer produced before Q-9 (spec Q22); kept as the control. `measure` reports each rule's top
against the text above it (reference: rule directly below the cell's bottom margin) and the gap to
the text below."""),
    "r1_rule_b_top": ("R1", measure_r1, """\
Variant B of R1: each between-row rule only as the top border of the cells beneath it (same
columns). Not markup the writer produces."""),
    "r1_rule_c_both": ("R1", measure_r1, """\
Variant C of R1: each between-row rule on both sides (bottom of the upper row and top of the lower
row, identical). This is the writer's markup since Q-9; the document is the writer's output
unchanged. Expected: as run 2 (label rule 96.30, under-spanner 121.55, under-header 146.55)."""),
}


def write_all(spec: pathlib.Path, out: pathlib.Path) -> list[str]:
    from cases import CASE_PAGE, write_case

    out.mkdir(parents=True, exist_ok=True)
    written = []

    def save(name, x, page=None):
        path = out / (name + ".docx")
        with clinify.options.using(docx=page or PageSetup()):
            clinify.write_clindoc(x, path)
        written.append(path.name)
        return path

    save("v2_auto_page", build_v2())
    save("v3_header_leading", build_v3())
    save("v4_header_footer", build_v4(), V4_PAGE)
    save("v5_rule_widths", build_v5())
    inputs = spec / "inputs"
    if (inputs / "cases" / "demog" / "data.csv").is_file():
        from cases import build_demog

        save("v6_demog", build_demog(inputs), CASE_PAGE)
    else:
        print("V6 skipped: %s not found (pass the spec directory)" % (inputs / "cases" / "demog"))
    save("v7_bottom_edge", build_v7())
    rewrite_docx(save("r1_rule_a_bottom", build_r1()), "bottom")
    rewrite_docx(save("r1_rule_b_top", build_r1()), "top")
    save("r1_rule_c_both", build_r1())
    (out / "README.md").write_text(readme(written), encoding="utf-8")
    return written


def readme(written: list[str]) -> str:
    lines = [
        "# Word check documents (spec 09 §9.4, V2-V7)",
        "",
        "Generated by `python examples/word_checks.py write`; do not edit. For each document: open it in",
        "Microsoft Word (record any repair prompt), export it with Word's own Save As PDF next to it",
        "under the same name (`<name>.pdf`), then run",
        "",
        "    python examples/word_checks.py measure <name> examples/out/word-checks/<name>.pdf",
        "",
        "Record the output and anything checked by hand in `IMPLEMENTER_LOG.md` (or `word-check/`), for",
        "Word on macOS and on Windows. V1 is done by hand (see `word-check/README.md`).",
        "",
    ]
    for name in written:
        item, _, text = ITEMS[name[:-5]]
        lines += ["## `%s` (%s)" % (name, item), "", text, ""]
    return "\n".join(lines)


def measure(item: str, pdf: pathlib.Path, as_json: bool) -> int:
    if item not in ITEMS:
        raise SystemExit("unknown item %r; one of %s" % (item, ", ".join(ITEMS)))
    words = G.extract_words(pdf)
    shapes = G.extract_shapes(pdf, max_height=14.0 if item.startswith("v5") else G.RULE_MAX_HEIGHT)
    data = {"pages": [{**w, **s} for w, s in zip(words, shapes)]}
    if item.startswith("v5"):
        data["dashes"] = dash_patterns(pdf)
    errors, notes = ITEMS[item][1](data)
    if as_json:
        print(json.dumps({"item": item, "pdf": str(pdf), "pages": len(data["pages"]), "passed": not errors,
                          "differences": errors, "measurements": notes}, indent=1))
    else:
        print("%s (%s): %s (%d pages)" % (item, ITEMS[item][0], "PASS" if not errors else "FAIL", len(data["pages"])))
        for e in errors:
            print("  " + e)
        for n in notes:
            print("  . " + n)
    return 0 if not errors else 1


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="word_checks", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    wr = sub.add_parser("write", help="write the V2-V7 documents and their README")
    wr.add_argument("spec_dir", nargs="?", help="clinify-cleanroom-spec checkout (default: ../clinify-cleanroom-spec)")
    wr.add_argument("--out", default=str(DEFAULT_OUT))
    me = sub.add_parser("measure", help="measure a PDF exported by Word from one of the documents")
    me.add_argument("item", choices=sorted(ITEMS))
    me.add_argument("pdf")
    me.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "write":
        spec = pathlib.Path(a.spec_dir) if a.spec_dir else pathlib.Path(
            os.environ.get("CLINIFY_SPEC_DIR", HERE.parent.parent / "clinify-cleanroom-spec"))
        for name in write_all(spec, pathlib.Path(a.out)):
            print("wrote", name)
        return 0
    return measure(a.item, pathlib.Path(a.pdf), a.json)


if __name__ == "__main__":
    sys.exit(main())
