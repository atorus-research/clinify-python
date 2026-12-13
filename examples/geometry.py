"""Reference geometry of case PDFs, and comparison of a Word-exported PDF with it (spec 09 §9.3-9.4).

Two commands::

    python examples/geometry.py extract [SPEC_DIR] [--out tests/fixtures/geometry]
    python examples/geometry.py compare CASE WORD_PDF [--fixtures tests/fixtures/geometry] [--json]

(``python -m examples.geometry ...`` from the repository root does the same.)

``extract`` reads ``inputs/cases/<case>/r-clinify-word.pdf`` from the specification repository
(default ``../clinify-cleanroom-spec`` or ``$CLINIFY_SPEC_DIR``) and writes one JSON fixture per
case.  It is run once; CI reads the fixtures and does not need poppler.

``compare`` extracts the same data from a PDF that Microsoft Word exported from a case document
written by this library (``examples/run_cases.py``), and checks it against the fixture of ``CASE``
(``demog``, ``alt`` or ``listing``) with the tolerances of 09 §9.4:

- the same page count;
- per page, the same multiset of words, and each word in the same line of the page; words that
  differ (missing, or not in the reference) are listed separately;
- each word's left edge and top within ±0.5 pt of the reference word, for every word the two pages
  share, even when other words on the page differ (where a text occurs a different number of times,
  its occurrences are paired nearest first; line numbers are then not compared);
- each rule (filled rectangle at most 2.5 pt high, not white) present with the same colour, its top
  and its left and right ends within ±0.5 pt; rules found only in the Word PDF are reported too.
  Abutting segments of one rule (Word draws one per cell) are joined first, on both sides;
- every font that shows visible text is Courier New, and the text sizes are those of the reference.

Padded rows (09 §9.4 step 2, 05 §5.10; Q23): the library gives a group-padded row exactly ``size``
of extra space, about 5 pt less than the reference.  For a word or rule in the body table with
``k`` padded rows at or above it on its page (its own row counts), the expected top is the
reference top - 5k pt, with a vertical tolerance of ±(tolerance + 0.2k) pt; left edges and rule
ends keep the plain tolerance.  Items with k = 0, and everything in the page header and footer
(below the bottom of the body area), are compared unchanged.  The padded rows are given by their
reference tops in ``PADDED_ROWS`` (only ``demog`` has any).  ``--no-pad-allowance`` turns this off,
to compare a PDF of the reference itself.

The exit status is 0 when every check passes and 1 otherwise; a report is printed (``--json`` for
a machine-readable one).

What is extracted, per page:

- ``words``: ``[text, xMin, yMin, xMax, yMax]`` from ``pdftotext -bbox`` (poppler), in points with
  the origin at the top left of the page, in pdftotext's reading order;
- ``rules``: ``[x0, top, x1, bottom, colour]`` for every filled rectangle at most 2.5 pt high, read
  from the page's content stream with pypdf (05 §5.2): the path operators ``re`` followed by a fill
  (``f``, ``F``, ``f*``, ``B``, ``B*``, ``b``, ``b*``), under the current transformation matrix,
  including form XObjects; clipping paths (``re W n``) are not fills.  A stroked horizontal line
  (``m``/``l`` then ``S``) at most 2.5 pt wide counts as the rectangle it covers, so renderers that
  stroke borders can be compared too.  Colours are ``#rrggbb``;
- ``text_fonts``: ``[font, size]`` pairs used by text-showing operators that show something other
  than spaces (font names without the subset prefix).

Tools: poppler's ``pdftotext`` must be on the PATH for extraction; pypdf (BSD-3-Clause) is needed
for rules and fonts.  Both are test-time tools only, not dependencies of the library.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from typing import Any, Optional

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
CASES = ("demog", "alt", "listing")
DEFAULT_FIXTURES = ROOT / "tests" / "fixtures" / "geometry"

RULE_MAX_HEIGHT = 2.5  # pt (09 §9.3)
POS_TOL = 0.5  # pt (09 §9.4)
LINE_GAP = 2.0  # pt: words whose tops differ by less than this are on the same line
FORMAT_VERSION = 1

# Padded-row allowance (09 §9.4 step 2, 05 §5.10; Q23).
PAD_SHIFT = 5.0  # pt by which each padded row at or above an item raises it, against the reference
PAD_TOL = 0.2  # pt of extra vertical tolerance per padded row (fit 13.9 ± 0.15 pt per row, 05 §5.5.4)
PAD_SAME_ROW = 1.0  # pt: an item whose top is at most this far above a padded row's top is in that row
# Reference tops of the group-padded rows, per case and 1-based page: the first lines of `demog`
# groups 2-4 (05 §5.10: 178.58, 229.10, 279.62 expected = reference - 5k for k = 1, 2, 3).  Group 1
# starts the page and takes rule_to_body instead (Q6), so it is not padded.
PADDED_ROWS = {"demog": {1: (183.58, 239.10, 294.62)}}
# Bottom of the body area in the cases (A4 landscape 595.3 pt, bottom margin 1417 twips, 05 §5.3.2):
# items below it are in the page footer and are never shifted.
CASE_BODY_BOTTOM = 11906 / 20 - 1417 / 20

# ---------------------------------------------------------------------------
# words (pdftotext -bbox)

_PAGE_RE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">')
_WORD_RE = re.compile(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>')


def pdftotext_version() -> str:
    exe = shutil.which("pdftotext")
    if exe is None:
        raise SystemExit("pdftotext (poppler) is needed on the PATH to extract words")
    out = subprocess.run([exe, "-v"], capture_output=True, text=True)
    return (out.stderr or out.stdout).splitlines()[0].strip()


def extract_words(pdf: pathlib.Path) -> list[dict]:
    """Per page: width, height and words ``[text, xMin, yMin, xMax, yMax]``."""
    pdftotext_version()
    out = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, check=True).stdout
    text = out.decode("utf-8")
    pages = []
    for chunk in text.split("</page>"):
        m = _PAGE_RE.search(chunk)
        if not m:
            continue
        words = [
            [html.unescape(w[4]), _r(w[0]), _r(w[1]), _r(w[2]), _r(w[3])]
            for w in _WORD_RE.findall(chunk[m.end():])
        ]
        pages.append({"width": _r(m.group(1)), "height": _r(m.group(2)), "words": words})
    return pages


def _r(v) -> float:
    return round(float(v), 3)


# ---------------------------------------------------------------------------
# rules and fonts (content stream, pypdf)


def _mul(a, b):
    """Product of two PDF matrices [a b c d e f] (a applied first)."""
    return [
        a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3],
        a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
        a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5],
    ]


def _apply(m, x, y):
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


def _hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(c * 255)))) for c in rgb)


def _colour(values) -> Optional[str]:
    v = [float(x) for x in values]
    if len(v) == 1:
        return _hex((v[0],) * 3)
    if len(v) == 3:
        return _hex(v)
    if len(v) == 4:
        c, m, y, k = v
        return _hex(((1 - c) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k)))
    return None


def _base_font(resources, name) -> str:
    try:
        font = resources["/Font"][name].get_object()
        base = str(font.get("/BaseFont", name))
    except Exception:  # pragma: no cover - unusual resources
        base = str(name)
    base = base.lstrip("/")
    return base.split("+", 1)[1] if re.match(r"^[A-Z]{6}\+", base) else base


def _visible(operands, op) -> bool:
    if op == "TJ":
        items = operands[0] if operands else []
        data = b"".join(bytes(_as_bytes(x)) for x in items if not isinstance(x, (int, float)) and _as_bytes(x) is not None)
    else:
        data = _as_bytes(operands[-1]) if operands else b""
    return bool(data) and any(b not in (0x20, 0x00) for b in data)


def _as_bytes(x):
    if isinstance(x, (bytes, bytearray)):
        return bytes(x)
    if hasattr(x, "original_bytes"):
        return x.original_bytes
    if isinstance(x, str):
        return x.encode("latin-1", "replace")
    return None


def extract_shapes(pdf: pathlib.Path, max_height: float = RULE_MAX_HEIGHT) -> list[dict]:
    """Per page: thin filled rectangles (rules) and the fonts of visible text.

    ``max_height`` is the greatest rule thickness kept (default 2.5 pt, 09 §9.3); the Word
    checks of ``word_checks.py`` raise it to see rules up to 12 pt (V5).
    """
    from pypdf import PdfReader
    from pypdf.generic import ContentStream

    reader = PdfReader(str(pdf))
    pages = []
    for page in reader.pages:
        height = float(page.mediabox.height)
        rules: list = []
        fonts: set = set()

        def run(content, resources, ctm):
            ops = ContentStream(content, reader).operations
            stack = []
            fill = stroke = "#000000"
            width = 1.0
            font = None
            path: list = []  # rectangles (4 corners) of "re"
            segs: list = []  # straight segments of m/l, for stroked rules
            cur = None
            for operands, op in ops:
                op = op.decode("latin-1") if isinstance(op, bytes) else op
                if op == "q":
                    stack.append((ctm, fill, stroke, width, font))
                elif op == "Q":
                    if stack:
                        ctm, fill, stroke, width, font = stack.pop()
                elif op == "w":
                    width = float(operands[0])
                elif op in ("G", "RG", "K", "SC", "SCN"):
                    nums = [v for v in operands if isinstance(v, (int, float))]
                    c = _colour(nums) if nums else None
                    if c is not None:
                        stroke = c
                elif op == "m":
                    cur = _apply(ctm, float(operands[0]), float(operands[1]))
                elif op == "l":
                    nxt = _apply(ctm, float(operands[0]), float(operands[1]))
                    if cur is not None:
                        segs.append((cur, nxt))
                    cur = nxt
                elif op == "cm":
                    ctm = _mul([float(v) for v in operands], ctm)
                elif op in ("g", "rg", "k", "sc", "scn"):
                    nums = [v for v in operands if isinstance(v, (int, float))]
                    c = _colour(nums) if nums else None
                    if c is not None:
                        fill = c
                elif op == "re":
                    x, y, w, h = (float(v) for v in operands)
                    pts = [_apply(ctm, x, y), _apply(ctm, x + w, y), _apply(ctm, x, y + h), _apply(ctm, x + w, y + h)]
                    path.append(pts)
                if op in ("S", "s", "B", "B*", "b", "b*"):
                    # a stroked horizontal line of width <= 2.5 pt is a rule too (LibreOffice
                    # draws borders this way); its rectangle is the line widened by half the width
                    half = width * abs(ctm[3]) / 2
                    for (xa, ya), (xb, yb) in segs:
                        if abs(ya - yb) < 0.01 and xa != xb and 0 < 2 * half <= max_height + 1e-6:
                            rules.append([_r(min(xa, xb)), _r(height - ya - half), _r(max(xa, xb)),
                                          _r(height - ya + half), stroke])
                if op in ("f", "F", "f*", "B", "B*", "b", "b*"):
                    for pts in path:
                        xs = [p[0] for p in pts]
                        ys = [p[1] for p in pts]
                        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
                        if 0 < y1 - y0 <= max_height + 1e-6:
                            rules.append([_r(x0), _r(height - y1), _r(x1), _r(height - y0), fill])
                if op in ("f", "F", "f*", "B", "B*", "b", "b*", "n", "S", "s"):
                    path, segs, cur = [], [], None
                if op == "Tf":
                    font = (_base_font(resources, operands[0]), float(operands[1]))
                elif op in ("Tj", "TJ", "'", '"'):
                    if font is not None and _visible(operands, op):
                        fonts.add((font[0], round(font[1], 2)))
                elif op == "Do":
                    try:
                        xo = resources["/XObject"][operands[0]].get_object()
                    except Exception:  # pragma: no cover
                        continue
                    if xo.get("/Subtype") == "/Form":
                        m = [float(v) for v in xo.get("/Matrix", [1, 0, 0, 1, 0, 0])]
                        run(xo, xo.get("/Resources", resources), _mul(m, ctm))

        resources = page.get("/Resources") or {}
        content = page.get_contents()
        if content is not None:
            run(content, resources, [1.0, 0.0, 0.0, 1.0, 0.0, 0.0])
        rules.sort(key=lambda r: (r[1], r[0]))
        pages.append({"rules": rules, "text_fonts": sorted([f, s] for f, s in fonts)})
    return pages


def extract(pdf: pathlib.Path) -> dict:
    pdf = pathlib.Path(pdf)
    words = extract_words(pdf)
    shapes = extract_shapes(pdf)
    if len(words) != len(shapes):
        raise SystemExit("page counts differ between pdftotext (%d) and pypdf (%d)" % (len(words), len(shapes)))
    import pypdf

    return {
        "format": FORMAT_VERSION,
        "source": pdf.name,
        "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
        "tools": {"words": pdftotext_version(), "rules": "pypdf %s" % pypdf.__version__},
        "pages": [{**w, **s} for w, s in zip(words, shapes)],
    }


# ---------------------------------------------------------------------------
# comparison


def _lines(words) -> list[int]:
    """Line number of each word: tops closer than LINE_GAP share a line."""
    order = sorted(range(len(words)), key=lambda i: words[i][2])
    out = [0] * len(words)
    line = -1
    last = None
    for i in order:
        top = words[i][2]
        if last is None or top - last >= LINE_GAP:
            line += 1
        out[i] = line
        last = top
    return out


def merge_rules(rules, gap: float = 0.6) -> list:
    """Join segments of one visible rule: same colour, top and bottom, ends touching or overlapping.

    Word draws a rule across a table row as one rectangle per cell plus the joints between cells,
    so the visible rule, whose ends are compared, is the union of those segments.
    """
    out: list = []
    for r in sorted(rules, key=lambda r: (r[4], round(r[1], 1), round(r[3], 1), r[0])):
        last = out[-1] if out else None
        if (last is not None and last[4] == r[4] and abs(last[1] - r[1]) < 0.05 and abs(last[3] - r[3]) < 0.05
                and r[0] <= last[2] + gap):
            last[2] = max(last[2], r[2])
        else:
            out.append(list(r))
    out.sort(key=lambda r: (r[1], r[0]))
    return out


def _is_white(colour: str) -> bool:
    return colour.lower() == "#ffffff"


def pad_allowance(case: str) -> Optional[dict]:
    """The padded-row allowance of ``case`` for ``compare`` (None when the case has no padded rows)."""
    pages = PADDED_ROWS.get(case)
    if not pages:
        return None
    return {"pages": pages, "body_bottom": CASE_BODY_BOTTOM}


def padded_above(pads, body_bottom: float, top: float) -> int:
    """k of 09 §9.4 step 2: padded rows (reference tops ``pads``) at or above an item at ``top``.

    An item below ``body_bottom`` is in the page footer and gets 0; so does one above every padded
    row (the page header, the column header, body rows before the first padded row).
    """
    if not pads or top >= body_bottom:
        return 0
    return sum(1 for p in pads if p <= top + PAD_SAME_ROW)


def compare(ref: dict, got: dict, tol: float = POS_TOL, allowance: Optional[dict] = None) -> list[str]:
    """Differences between a reference fixture and an extraction (empty when they agree).

    ``allowance`` (from ``pad_allowance``) shifts the expected tops of items below padded rows.
    """
    errors: list[str] = []
    if len(ref["pages"]) != len(got["pages"]):
        errors.append("page count: reference %d, got %d" % (len(ref["pages"]), len(got["pages"])))
    for n, (rp, gp) in enumerate(zip(ref["pages"], got["pages"]), start=1):
        pads, bottom = (), float("inf")
        if allowance is not None:
            pads = allowance["pages"].get(n, ())
            bottom = allowance["body_bottom"]
        errors.extend("page %d: %s" % (n, e) for e in _compare_page(rp, gp, tol, pads, bottom))
    return errors


def _compare_page(rp: dict, gp: dict, tol: float, pads=(), body_bottom: float = float("inf")) -> list[str]:
    errs: list[str] = []
    # words: multiset, then pairing within each text by (line, left)
    rl, gl = _lines(rp["words"]), _lines(gp["words"])
    rby, gby = defaultdict(list), defaultdict(list)
    for i, w in enumerate(rp["words"]):
        rby[w[0]].append((rl[i], w[1], w))
    for i, w in enumerate(gp["words"]):
        gby[w[0]].append((gl[i], w[1], w))
    missing = {t: len(v) - len(gby.get(t, ())) for t, v in rby.items() if len(v) > len(gby.get(t, ()))}
    extra = {t: len(v) - len(rby.get(t, ())) for t, v in gby.items() if len(v) > len(rby.get(t, ()))}
    if missing:
        errs.append("words missing: %s" % _fmt_counts(missing))
    if extra:
        errs.append("words not in the reference: %s" % _fmt_counts(extra))
    same = not missing and not extra
    for text, refs in rby.items():
        gots = gby.get(text)
        if not gots:
            continue
        if len(refs) == len(gots):
            pairs = list(zip(sorted(refs), sorted(gots)))
        else:
            pairs = _nearest_pairs(refs, gots)
        for (rli, _, rw), (gli, _, gw) in pairs:
            # Line numbers are comparable only when the pages have the same words: an extra or
            # missing line renumbers every line below it.
            if same and rli != gli:
                errs.append("word %r on line %d, reference line %d" % (text, gli + 1, rli + 1))
            k = padded_above(pads, body_bottom, rw[2])
            ey = rw[2] - PAD_SHIFT * k
            dx, dy = gw[1] - rw[1], gw[2] - ey
            if abs(dx) > tol or abs(dy) > tol + PAD_TOL * k:
                if k:
                    errs.append("word %r at (%.2f, %.2f), expected (%.2f, %.2f) (reference %.2f - %d padded row(s) x %g):"
                                " off by (%+.2f, %+.2f), tolerance (%.2f, %.2f)"
                                % (text, gw[1], gw[2], rw[1], ey, rw[2], k, PAD_SHIFT, dx, dy, tol, tol + PAD_TOL * k))
                else:
                    errs.append("word %r at (%.2f, %.2f), reference (%.2f, %.2f): off by (%+.2f, %+.2f)"
                                % (text, gw[1], gw[2], rw[1], rw[2], dx, dy))
    # rules: each reference rule matched once
    pool = [r for r in merge_rules(gp["rules"]) if not _is_white(r[4])]
    for r in (r for r in merge_rules(rp["rules"]) if not _is_white(r[4])):
        k = padded_above(pads, body_bottom, r[1])
        ey = r[1] - PAD_SHIFT * k
        ytol = tol + PAD_TOL * k
        best = None
        for j, g in enumerate(pool):
            if g[4] != r[4]:
                continue
            # distance in units of the tolerance, so a shifted top's wider tolerance counts as such
            d = max(abs(g[1] - ey) / ytol, abs(g[0] - r[0]) / tol, abs(g[2] - r[2]) / tol) if tol > 0 else \
                max(abs(g[1] - ey), abs(g[0] - r[0]), abs(g[2] - r[2]))
            if best is None or d < best[0]:
                best = (d, j)
        if best is None or best[0] > (1.0 if tol > 0 else 0.0):
            near = ""
            if best is not None:
                g = pool[best[1]]
                near = "; nearest differs by %.2f pt" % max(abs(g[1] - ey), abs(g[0] - r[0]), abs(g[2] - r[2]))
            where = "at top %.2f" % r[1] if not k else "at top %.2f (reference %.2f - %d padded row(s) x %g)" % (
                ey, r[1], k, PAD_SHIFT)
            errs.append("rule %s from x %.2f to %.2f %s not found%s" % (r[4], r[0], r[2], where, near))
        else:
            pool.pop(best[1])
    for g in pool:
        errs.append("rule %s from x %.2f to %.2f at top %.2f is not in the reference" % (g[4], g[0], g[2], g[1]))
    # fonts of visible text
    for font, size in gp["text_fonts"]:
        if not re.sub(r"[\s_-]", "", font).lower().startswith("couriernew"):
            errs.append("visible text in font %s (expected Courier New)" % font)
    rs = sorted({s for _, s in rp["text_fonts"]})
    gs = sorted({s for _, s in gp["text_fonts"]})
    if rs != gs:
        errs.append("text sizes %s, reference %s" % (gs, rs))
    return errs


def _nearest_pairs(refs: list, gots: list) -> list:
    """Pair occurrences of one text that appears a different number of times on the two pages.

    Closest pairs first (by the larger of the horizontal and vertical distance), each occurrence
    used once; the occurrences left over are the ones counted as missing or extra.
    """
    cand = sorted(
        (max(abs(g[2][1] - r[2][1]), abs(g[2][2] - r[2][2])), i, j)
        for i, r in enumerate(refs) for j, g in enumerate(gots)
    )
    used_r, used_g, pairs = set(), set(), []
    for _, i, j in cand:
        if i not in used_r and j not in used_g:
            used_r.add(i)
            used_g.add(j)
            pairs.append((refs[i], gots[j]))
    return sorted(pairs, key=lambda p: p[0])


def _fmt_counts(d: dict) -> str:
    items = sorted(d.items())
    s = ", ".join("%r x%d" % kv if kv[1] > 1 else repr(kv[0]) for kv in items[:12])
    return s + (" and %d more" % (len(items) - 12) if len(items) > 12 else "")


# ---------------------------------------------------------------------------
# command line


def _spec_dir(arg: Optional[str]) -> pathlib.Path:
    if arg:
        return pathlib.Path(arg)
    return pathlib.Path(os.environ.get("CLINIFY_SPEC_DIR", ROOT.parent / "clinify-cleanroom-spec"))


def load_fixture(case: str, folder: pathlib.Path = DEFAULT_FIXTURES) -> dict:
    return json.loads((pathlib.Path(folder) / ("%s.json" % case)).read_text(encoding="utf-8"))


def write_fixture(data: dict, path: pathlib.Path) -> None:
    """JSON with one word, rule or font per line, so diffs of regenerated fixtures stay readable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    dump = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    out = ["{"]
    for k in ("format", "source", "sha256", "tools"):
        out.append(' %s: %s,' % (dump(k), dump(data[k])))
    out.append(' "pages": [')
    for n, page in enumerate(data["pages"]):
        out.append('  {"width": %s, "height": %s,' % (dump(page["width"]), dump(page["height"])))
        for key in ("words", "rules", "text_fonts"):
            items = page[key]
            out.append('   %s: [' % dump(key))
            out.extend("    %s%s" % (dump(it), "," if i < len(items) - 1 else "") for i, it in enumerate(items))
            out.append("   ]%s" % ("," if key != "text_fonts" else ""))
        out.append("  }%s" % ("," if n < len(data["pages"]) - 1 else ""))
    out.append(" ]")
    out.append("}")
    text = "\n".join(out) + "\n"
    assert json.loads(text) == data
    path.write_text(text, encoding="utf-8")


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="geometry", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("extract", help="write fixtures from the reference PDFs")
    ex.add_argument("spec_dir", nargs="?", help="clinify-cleanroom-spec checkout (default: ../clinify-cleanroom-spec)")
    ex.add_argument("--out", default=str(DEFAULT_FIXTURES))
    co = sub.add_parser("compare", help="compare a Word-exported PDF with a case fixture")
    co.add_argument("case", choices=CASES)
    co.add_argument("pdf", help="PDF exported by Word from the case document")
    co.add_argument("--fixtures", default=str(DEFAULT_FIXTURES))
    co.add_argument("--json", action="store_true", help="print the result as JSON")
    co.add_argument("--tolerance", type=float, default=POS_TOL, help="position tolerance in pt (default 0.5)")
    co.add_argument("--no-pad-allowance", action="store_true",
                    help="compare padded rows at the reference positions (for a PDF of the reference itself)")
    a = ap.parse_args(argv)

    if a.cmd == "extract":
        spec = _spec_dir(a.spec_dir)
        for case in CASES:
            pdf = spec / "inputs" / "cases" / case / "r-clinify-word.pdf"
            data = extract(pdf)
            data["source"] = "inputs/cases/%s/r-clinify-word.pdf" % case
            out = pathlib.Path(a.out) / ("%s.json" % case)
            write_fixture(data, out)
            print("%s: %d pages, %d words, %d rules -> %s" % (
                case, len(data["pages"]), sum(len(p["words"]) for p in data["pages"]),
                sum(len(p["rules"]) for p in data["pages"]), out))
        return 0

    ref = load_fixture(a.case, pathlib.Path(a.fixtures))
    got = extract(pathlib.Path(a.pdf))
    allowance = None if a.no_pad_allowance else pad_allowance(a.case)
    errors = compare(ref, got, a.tolerance, allowance)
    if a.json:
        print(json.dumps({"case": a.case, "pdf": str(a.pdf), "tools": got["tools"], "passed": not errors,
                          "pad_allowance": allowance is not None, "differences": errors}, indent=1))
    else:
        print("%s: %s (%d pages; %s; %s)" % (a.case, "PASS" if not errors else "FAIL", len(got["pages"]),
                                            got["tools"]["words"], got["tools"]["rules"]))
        if allowance is not None:
            print("  (padded-row allowance of 09 §9.4 step 2: %g pt per padded row at or above an item, "
                  "tolerance +%g pt per row)" % (PAD_SHIFT, PAD_TOL))
        for e in errors:
            print("  " + e)
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
