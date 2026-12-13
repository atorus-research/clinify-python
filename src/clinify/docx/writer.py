"""WordprocessingML for tables, text blocks and the document (spec 06)."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import BinaryIO, Iterable, Iterator, Optional

from .. import defaults as D
from ..errors import ClinifyError
from ..look import Look, Rule
from ..render.grid import (
    Cell,
    GridRow,
    LookResolver,
    TableRenderer,
    effective_house,
    effective_rules,
    text_block_rows,
)
from .package import CONTENT_TYPES, DOCUMENT_RELS, PACKAGE_RELS, Package, core_xml
from .xml import DECL, NS, EscapeCache, attr

MAX_CELLS = 63  # [MS-OI29500] 2.1.168 c
MAX_TWIPS = 31680
_BORDER_STYLE = {"solid": "single", "double": "double", "dotted": "dotted", "dashed": "dashed"}
_JC = {"left": None, "center": "center", "right": "right", "justify": "both"}
_VALIGN = {"top": None, "middle": "center", "bottom": "bottom"}
_FIELD = re.compile(r"(\{PAGE\}|\{NUMPAGES\})")

SEPARATOR = (
    '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/>'
    '<w:rPr><w:sz w:val="2"/></w:rPr></w:pPr>'
    '<w:r><w:rPr><w:sz w:val="2"/></w:rPr><w:br w:type="page"/></w:r></w:p>'
)


def tw(pt: float) -> int:
    """Points to twips, rounded."""
    return int(round(pt * 20))


def rule_xml(side: str, rule: Rule) -> str:
    sz = min(max(int(round(rule.width * 8)), 2), 96)
    return '<w:%s w:val="%s" w:sz="%d" w:space="0" w:color="%s"/>' % (
        side, _BORDER_STYLE[rule.style], sz, rule.color.lstrip("#"),
    )


# ---------------------------------------------------------------------------
# rules between rows (06 §6.6 as changed by QUESTIONS.md Q-9)
#
# 06 §6.6 writes every rule on exactly one side of one row.  Word (word-check/, runs 1 and 2) gives
# a w:bottom border of a row no space of its own: it draws the line from the row's lower edge down
# into the row beneath, over that row's top cell margin, and moves the text below only when the
# margin is narrower than the line.  A w:top border instead takes its width above the cell's
# content.  The reference documents have every rule taking its width between the rows (05 §5.5.2),
# so each rule that has a row beneath it in the same table is also written, identically, as the
# w:top border of the cells beneath it over the same columns ("both sides"; R1 variant C, which Word
# placed at the reference positions).  The two borders on the shared edge are equal, so the
# conflict rule of ECMA-376 §17.4.66 cannot change what is drawn.  The bottom border stays, so a
# rule is still drawn where the row beneath is not the one written after it (a header row that
# Word repeats on a page it starts) or does not lie wholly under the rule.


def ruled_spans(row: GridRow) -> Optional[list]:
    """(first grid column, end column, rule below) of each cell of ``row``; None if no rule below."""
    cells = row.cells
    for c in cells:
        if c.rule_below is not None:
            break
    else:
        return None
    out = []
    col = 0
    for c in cells:
        out.append((col, col + c.span, c.rule_below))
        col += c.span
    return out


def carry_rules(spans: Optional[list], row: GridRow) -> GridRow:
    """``row`` with each rule of the row above (``spans``) copied onto the top of the cells under it.

    A cell gets the rule when every cell above it carries that same rule below; a cell that has a
    top rule of its own (``above_caption``) keeps it.
    """
    if spans is None:
        return row
    cells = []
    col = 0
    changed = False
    for c in row.cells:
        a, z = col, col + c.span
        col = z
        if c.rule_above is None:
            over = [r for s, e, r in spans if s < z and e > a]
            if over and over[0] is not None and all(r == over[0] for r in over):
                c = replace(c, rule_above=over[0])
                changed = True
        cells.append(c)
    return replace(row, cells=cells) if changed else row


def chain_rows(rows: Iterable[GridRow], spans: Optional[list] = None) -> Iterator[GridRow]:
    """The rows of one table in order, each carrying the rules of the row above (see above)."""
    for row in rows:
        row = carry_rules(spans, row)
        spans = ruled_spans(row)
        yield row


class Emitter:
    """Turns grid cells and rows into XML text, caching everything that repeats (08 §8.3)."""

    def __init__(self, doc_font: str, doc_size: float, numpages: int):
        self.doc_font = doc_font
        self.doc_size = doc_size
        self.numpages = numpages
        self.esc = EscapeCache()
        self._rpr: dict = {}
        self._prefix: dict = {}
        self._trpr: dict = {}

    # -- run properties (06 §6.4) ---------------------------------------------

    def rpr(self, look: Look) -> str:
        k = id(look)
        hit = self._rpr.get(k)
        if hit is not None:
            return hit[0]
        parts = []
        if look.font != self.doc_font:
            f = attr(look.font)
            parts.append('<w:rFonts w:ascii="%s" w:hAnsi="%s" w:cs="%s" w:eastAsia="%s"/>' % (f, f, f, f))
        if look.bold:
            parts.append("<w:b/><w:bCs/>")
        if look.italic:
            parts.append("<w:i/><w:iCs/>")
        if look.color and look.color != "#000000":
            parts.append('<w:color w:val="%s"/>' % look.color.lstrip("#"))
        if look.size != self.doc_size:
            hp = int(round(look.size * 2))
            parts.append('<w:sz w:val="%d"/><w:szCs w:val="%d"/>' % (hp, hp))
        if look.underline:
            parts.append('<w:u w:val="single"/>')
        s = "<w:rPr>%s</w:rPr>" % "".join(parts) if parts else ""
        self._rpr[k] = (s, look)  # keep the look alive so its id stays unique
        return s

    # -- cells (06 §6.3, §6.4, §6.6) -------------------------------------------

    def cell_prefix(self, c: Cell) -> str:
        look = c.look
        key = (id(look), c.width, c.span, c.margin_top, c.margin_bottom, id(c.rule_above), id(c.rule_below),
               c.keep_next, c.leading, c.space_after, c.forced_align)
        hit = self._prefix.get(key)
        if hit is not None:
            return hit[0]
        tc = ['<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>' % c.width]
        if c.span > 1:
            tc.append('<w:gridSpan w:val="%d"/>' % c.span)
        if c.rule_above is not None or c.rule_below is not None:
            tc.append("<w:tcBorders>")
            if c.rule_above is not None:
                tc.append(rule_xml("top", c.rule_above))
            if c.rule_below is not None:
                tc.append(rule_xml("bottom", c.rule_below))
            tc.append("</w:tcBorders>")
        if look.fill:
            tc.append('<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % look.fill.lstrip("#"))
        if look.wrap is False:
            tc.append("<w:noWrap/>")
        mt, mb = tw(c.margin_top), tw(c.margin_bottom)
        ml, mr = tw(look.space_left), tw(look.space_right)
        lr = ml != tw(D.CELL_LR) or mr != tw(D.CELL_LR)
        if mt or mb or lr:
            tc.append("<w:tcMar>")
            if mt:
                tc.append('<w:top w:w="%d" w:type="dxa"/>' % mt)
            if lr:
                tc.append('<w:left w:w="%d" w:type="dxa"/>' % ml)
            if mb:
                tc.append('<w:bottom w:w="%d" w:type="dxa"/>' % mb)
            if lr:
                tc.append('<w:right w:w="%d" w:type="dxa"/>' % mr)
            tc.append("</w:tcMar>")
        va = _VALIGN[look.valign]
        if va:
            tc.append('<w:vAlign w:val="%s"/>' % va)
        tc.append("</w:tcPr><w:p>")
        ppr = []
        if c.keep_next:
            ppr.append("<w:keepNext/>")
        if c.leading is not None:
            ppr.append('<w:spacing w:before="0" w:after="0" w:line="%d" w:lineRule="auto"/>' % int(round(240 * c.leading)))
        elif c.space_after:
            ppr.append('<w:spacing w:before="0" w:after="%d"/>' % c.space_after)
        if look.indent:
            ppr.append('<w:ind w:left="%d"/>' % tw(look.indent))
        jc = _JC[c.forced_align or look.align]
        if jc:
            ppr.append('<w:jc w:val="%s"/>' % jc)
        rpr = self.rpr(look)
        if rpr:
            ppr.append(rpr)  # paragraph mark: keeps empty cells at the text's line height
        if ppr:
            tc.append("<w:pPr>%s</w:pPr>" % "".join(ppr))
        s = "".join(tc)
        self._prefix[key] = (s, look, c.rule_above, c.rule_below)
        return s

    def runs(self, text: str, look: Look, fields: bool) -> str:
        if text == "":
            return ""
        rpr = self.rpr(look)
        if fields and "{" in text:
            out = []
            for i, piece in enumerate(_FIELD.split(text)):
                if i % 2 == 1:
                    instr, cached = (" PAGE ", "1") if piece == "{PAGE}" else (" NUMPAGES ", str(self.numpages))
                    out.append('<w:fldSimple w:instr="%s"><w:r>%s<w:t>%s</w:t></w:r></w:fldSimple>' % (instr, rpr, cached))
                elif piece:
                    out.append(self._plain_runs(piece, rpr))
            return "".join(out)
        return self._plain_runs(text, rpr)

    def _plain_runs(self, text: str, rpr: str) -> str:
        if "\n" not in text:
            return '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, self.esc(text))
        lines = text.split("\n")
        out = ['<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, self.esc(lines[0]))]
        for ln in lines[1:]:
            out.append('<w:r>%s<w:br/><w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, self.esc(ln)))
        return "".join(out)

    def cell(self, c: Cell) -> str:
        return self.cell_prefix(c) + self.runs(c.text, c.look, c.fields) + "</w:p></w:tc>"

    # -- rows (06 §6.3, §6.5) -------------------------------------------------

    def trpr(self, row: GridRow) -> str:
        top = max((c.margin_top for c in row.cells), default=0)
        bottom = max((c.margin_bottom for c in row.cells), default=0)
        key = (row.pitch, row.pitch_rule, top, bottom, row.repeat, row.cant_split)
        hit = self._trpr.get(key)
        if hit is not None:
            return hit
        parts = []
        if row.cant_split:
            parts.append("<w:cantSplit/>")
        if row.pitch is not None and row.pitch_rule != "auto":
            if row.pitch_rule == "exact":
                val = tw(row.pitch + top)  # Word adds the bottom margin ([MS-OI29500] 2.1.180 d)
                rule = "exact"
            else:
                val = tw(row.pitch + top + bottom)
                rule = "atLeast"
            val = min(max(val, 1), MAX_TWIPS)
            parts.append('<w:trHeight w:val="%d" w:hRule="%s"/>' % (val, rule))
        if row.repeat:
            parts.append("<w:tblHeader/>")
        s = "<w:trPr>%s</w:trPr>" % "".join(parts) if parts else ""
        self._trpr[key] = s
        return s

    def row(self, row: GridRow) -> str:
        cells = row.cells
        if len(cells) > MAX_CELLS:
            raise ClinifyError("a row has more than %d cells, which Word cannot open; use clin_alt_pages" % MAX_CELLS)
        if row.kind == "body" and not any(c.fields for c in cells):
            pre = self.cell_prefix
            esc = self.esc
            parts = ["<w:tr>", self.trpr(row)]
            for c in cells:
                t = c.text
                if t and "\n" not in t:
                    parts.append(pre(c))
                    parts.append('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r></w:p></w:tc>' % (self.rpr(c.look), esc(t)))
                else:
                    parts.append(self.cell(c))
            parts.append("</w:tr>")
            return "".join(parts)
        return "<w:tr>" + self.trpr(row) + "".join(self.cell(c) for c in cells) + "</w:tr>"

    # -- tables -----------------------------------------------------------------

    @staticmethod
    def table_open(widths, align: str) -> str:
        for w in widths:
            if not isinstance(w, int) or w <= 0:
                raise ClinifyError("column widths must be positive whole twips; got %r" % (widths,))
        if len(widths) > MAX_CELLS:
            raise ClinifyError("a page has more than %d columns, which Word cannot open; use clin_alt_pages" % MAX_CELLS)
        return (
            '<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="%s"/><w:tblLayout w:type="fixed"/>'
            '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="%d" w:type="dxa"/>'
            '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="%d" w:type="dxa"/></w:tblCellMar>'
            '<w:tblLook w:val="0000"/></w:tblPr><w:tblGrid>%s</w:tblGrid>'
            % (sum(widths), align, tw(D.CELL_LR), tw(D.CELL_LR), "".join('<w:gridCol w:w="%d"/>' % w for w in widths))
        )


# ---------------------------------------------------------------------------
# document


class DocumentParts:
    """Resolved text blocks and settings of one document."""

    def __init__(self, doc, setup):
        s = doc.spec
        self.doc = doc
        self.setup = setup
        self.house = effective_house(s.house)
        self.rules = effective_rules(s.rules, self.house)
        self.looks = LookResolver(self.house, s.surface_styles, s.part_styles, {})
        own = s.pitch  # Q-5 answer: see DocSpec.pitch
        self.pitch_rule = own.effective_rule
        self.title_pitch = own.title
        self.footnote_pitch = own.footnote
        self.renderers = [TableRenderer(t.spec, setup, i) for i, t in enumerate(s.tables)]
        for r in self.renderers:  # widths and column counts are checked before anything is written
            for k in range(len(r.sets)):
                widths = r.layout(k)["widths"]
                Emitter.table_open(widths, "left")
        self.n_planned = sum(len(r.plan) for r in self.renderers)
        self.numpages = self.n_planned + (1 if s.footnote_page is not None and s.footnote_page.lines else 0)
        base = D.BASE_LOOK
        for lv in (self.house.parts.get("table"),):
            if lv is not None:
                base = lv.whole.merged_over(base)
        self.doc_font = base.font
        self.doc_size = base.size

    def block(self, part: str):
        block = getattr(self.doc.spec, part)
        pitch = self.title_pitch if part == "titles" else self.footnote_pitch
        return text_block_rows(block, part, self.looks, self.rules, pitch, self.pitch_rule, self.setup.content_width)


def styles_xml(font: str, size: float) -> str:
    f = attr(font)
    hp = int(round(size * 2))
    return (
        DECL
        + "<w:styles %s><w:docDefaults><w:rPrDefault><w:rPr>" % NS
        + '<w:rFonts w:ascii="%s" w:hAnsi="%s" w:cs="%s" w:eastAsia="%s"/>' % (f, f, f, f)
        + '<w:sz w:val="%d"/><w:szCs w:val="%d"/><w:lang w:val="en-US"/>' % (hp, hp)
        + "</w:rPr></w:rPrDefault>"
        '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
        "</w:docDefaults>"
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/>'
        '<w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/>'
        '<w:left w:w="%d" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="%d" w:type="dxa"/>'
        "</w:tblCellMar></w:tblPr></w:style></w:styles>" % (tw(D.CELL_LR), tw(D.CELL_LR))
    )


SETTINGS = (
    DECL
    + "<w:settings %s>" % NS
    + '<w:defaultTabStop w:val="720"/><w:compat>'
    '<w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'
    "</w:compat></w:settings>"
)


def text_table(em: Emitter, built) -> str:
    widths, rows = built
    return em.table_open(widths, "center") + "".join(em.row(r) for r in chain_rows(rows)) + "</w:tbl>"


def hdr_ftr_xml(root: str, em: Emitter, built) -> str:
    body = text_table(em, built) if built else "<w:p/>"
    return DECL + "<w:%s %s>%s</w:%s>" % (root, NS, body, root)


def sect_pr(setup) -> str:
    orient = ' w:orient="landscape"' if setup.orientation == "landscape" else ""
    return (
        '<w:sectPr><w:headerReference w:type="default" r:id="rIdH1"/>'
        '<w:footerReference w:type="default" r:id="rIdF1"/>'
        '<w:pgSz w:w="%d" w:h="%d"%s/>'
        '<w:pgMar w:top="%d" w:right="%d" w:bottom="%d" w:left="%d" w:header="%d" w:footer="%d" w:gutter="0"/>'
        "</w:sectPr>"
        % (setup.width, setup.height, orient, setup.margin_top, setup.margin_right, setup.margin_bottom,
           setup.margin_left, setup.header, setup.footer)
    )


def write_document(doc, fh: BinaryIO, setup, compresslevel: int = 6) -> None:
    """Write ``doc`` as a .docx package to the binary file object ``fh``."""
    parts = DocumentParts(doc, setup)
    em = Emitter(parts.doc_font, parts.doc_size, parts.numpages)
    titles = parts.block("titles")
    footnotes = parts.block("footnotes")
    fnpage = parts.block("footnote_page")
    first_title = None
    if doc.spec.titles is not None and doc.spec.titles.lines:
        first_title = " ".join(doc.spec.titles.render_line(doc.spec.titles.lines[0]))

    pkg = Package(fh, compresslevel)
    try:
        pkg.write_part("[Content_Types].xml", CONTENT_TYPES)
        pkg.write_part("_rels/.rels", PACKAGE_RELS)
        pkg.write_part("docProps/core.xml", core_xml(first_title))
        out = pkg.open_stream("word/document.xml")
        try:
            _write_body(out, em, parts, fnpage, setup)
        finally:
            out.close()
        pkg.write_part("word/styles.xml", styles_xml(parts.doc_font, parts.doc_size))
        pkg.write_part("word/settings.xml", SETTINGS)
        pkg.write_part("word/header1.xml", hdr_ftr_xml("hdr", em, titles))
        pkg.write_part("word/footer1.xml", hdr_ftr_xml("ftr", em, footnotes))
        pkg.write_part("word/_rels/document.xml.rels", DOCUMENT_RELS)
    finally:
        pkg.close()


def _write_body(out, em: Emitter, parts: DocumentParts, fnpage, setup) -> None:
    out.write(DECL + "<w:document %s><w:body>" % NS)
    if fnpage is not None:
        out.write(text_table(em, fnpage))
        out.write(SEPARATOR)
    header_cache: dict = {}
    remaining = parts.n_planned
    for r in parts.renderers:
        for grid in r.grids():
            out.write(em.table_open(grid.widths_twips, grid.align))
            spans = None
            if grid.label_row is not None:
                out.write(em.row(grid.label_row))
                spans = ruled_spans(grid.label_row)
            # The label row's rule is the same on every page of a layout, so the header rows (with
            # the rules they carry, Q-9) are too.
            hk = (r.table_index, grid.layout_key, grid.label_row is not None)
            hit = header_cache.get(hk)
            if hit is None:
                heads = list(chain_rows(grid.header_rows, spans))
                hit = ("".join(em.row(h) for h in heads), ruled_spans(heads[-1]) if heads else spans)
                header_cache[hk] = hit
            hx, spans = hit
            out.write(hx)
            for row in grid.body_rows:
                if spans is not None:
                    row = carry_rules(spans, row)
                out.write(em.row(row))
                spans = ruled_spans(row)
            if grid.caption_row is not None:
                out.write(em.row(carry_rules(spans, grid.caption_row)))
            out.write("</w:tbl>")
            remaining -= 1
            if remaining:
                out.write(SEPARATOR)
    # The final paragraph ends the last table; the section properties of the (only) section
    # follow it as the last child of w:body.  ECMA-376 Part 1 §17.6.17 defines this body-level
    # w:sectPr as the properties of the document's final section, while a w:sectPr inside a
    # paragraph's w:pPr (§17.6.18) marks the END of a section at that paragraph.  Writing it in
    # the final paragraph (as 06 §6.2 shows) therefore left a further, empty last section with
    # no properties of its own, which Word laid out on its default page (US Letter portrait) with
    # the inherited header and footer -- the extra last page seen in Word (word-check/,
    # 2026-12-12).  See QUESTIONS.md Q-8.
    out.write("<w:p/>%s</w:body></w:document>" % sect_pr(setup))
