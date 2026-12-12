"""Notebook HTML preview (spec 07): pages drawn from the same grids as the Word writer."""

from __future__ import annotations

import html
from typing import Optional, Sequence

from . import defaults as D
from .render.grid import Cell, GridRow, LookResolver, TableRenderer, effective_house, effective_rules, text_block_rows

_VALIGN = {"top": "top", "middle": "middle", "bottom": "bottom"}
_RULE_CSS = {"solid": "solid", "double": "double", "dotted": "dotted", "dashed": "dashed"}


class _Html:
    def __init__(self, setup, page_no: int, numpages: int):
        self.setup = setup
        self.scale = 900.0 / (setup.width / 20.0)  # px per point
        self.page_no = page_no
        self.numpages = numpages

    def px(self, pt: float) -> str:
        return "%.2fpx" % (pt * self.scale)

    def rule(self, r) -> str:
        w = max(1, int(round(r.width * self.scale)))
        if r.style == "double":
            w = max(w, 3)
        return "%dpx %s %s" % (w, _RULE_CSS[r.style], r.color)

    def cell(self, c: Cell) -> str:
        lk = c.look
        st = [
            "font-family:'%s','Courier New',monospace" % lk.font.replace("'", ""),
            "font-size:%s" % self.px(lk.size),
            "font-weight:%s" % ("bold" if lk.bold else "normal"),
            "font-style:%s" % ("italic" if lk.italic else "normal"),
            "text-decoration:%s" % ("underline" if lk.underline else "none"),
            "color:%s" % lk.color,
            "text-align:%s" % (c.forced_align or lk.align),
            "vertical-align:%s" % _VALIGN[lk.valign],
            "padding:%s %s %s %s" % (self.px(c.margin_top), self.px(lk.space_right), self.px(c.margin_bottom),
                                     self.px(lk.space_left + (lk.indent or 0))),
            "white-space:%s" % ("pre" if lk.wrap is False else "pre-wrap"),
            "line-height:%s" % ("%.2f" % (1.15 * c.leading) if c.leading else "1.15"),
            "overflow:hidden",
        ]
        if lk.fill:
            st.append("background:%s" % lk.fill)
        if c.rule_above is not None:
            st.append("border-top:%s" % self.rule(c.rule_above))
        if c.rule_below is not None:
            st.append("border-bottom:%s" % self.rule(c.rule_below))
        text = c.text
        if c.fields:
            text = text.replace("{PAGE}", str(self.page_no)).replace("{NUMPAGES}", str(self.numpages))
        span = ' colspan="%d"' % c.span if c.span > 1 else ""
        return '<td%s style="%s">%s</td>' % (span, ";".join(st), html.escape(text))

    def row(self, r: GridRow, extra: str = "") -> str:
        st = ""
        if r.pitch is not None and r.pitch_rule != "auto":
            st = ' style="height:%s%s"' % (self.px(r.pitch), extra)
        elif extra:
            st = ' style="%s"' % extra.lstrip(";")
        return "<tr%s>%s</tr>" % (st, "".join(self.cell(c) for c in r.cells))

    def table(self, widths, rows_html: str, align: str) -> str:
        total = sum(widths)
        margin = {"left": "margin:0", "center": "margin:0 auto", "right": "margin:0 0 0 auto"}[align]
        cols = "".join('<col style="width:%s">' % self.px(w / 20.0) for w in widths)
        return (
            '<table style="border-collapse:collapse;table-layout:fixed;width:%s;%s;border:none">'
            "<colgroup>%s</colgroup>%s</table>" % (self.px(total / 20.0), margin, cols, rows_html)
        )

    def sheet(self, inner: str) -> str:
        s = self.setup
        pad = "%s %s %s %s" % (self.px(s.margin_top / 20.0 / 2), self.px(s.margin_right / 20.0),
                               self.px(s.margin_bottom / 20.0 / 2), self.px(s.margin_left / 20.0))
        return (
            '<div style="width:900px;box-sizing:border-box;background:#ffffff;color:#000000;'
            'outline:1px solid #cccccc;margin:0 0 16px 0;padding:%s">%s</div>' % (pad, inner)
        )


def _block_html(h: _Html, built) -> str:
    if not built:
        return ""
    widths, rows = built
    return h.table(widths, "".join(h.row(r) for r in rows), "center")


def preview_html(x, pages: Optional[Sequence[int]] = None) -> str:
    """HTML fragment for a ClinTable or ClinDoc; ``pages`` are 1-based numbers of the document."""
    from .doc import ClinDoc, as_clindoc

    doc = x if isinstance(x, ClinDoc) else as_clindoc(x)
    s = doc.spec
    setup = D.clinify_docx_default()
    house = effective_house(s.house)
    rules = effective_rules(s.rules, house)
    looks = LookResolver(house, s.surface_styles, s.part_styles, {})
    first = s.pitch  # the document's own text pitches (Q-5 answer, see DocSpec.pitch)
    renderers = [TableRenderer(t.spec, setup, i) for i, t in enumerate(s.tables)]
    has_fnp = s.footnote_page is not None and bool(s.footnote_page.lines)
    n_planned = sum(len(r.plan) for r in renderers)
    numpages = n_planned + (1 if has_fnp else 0)
    width = setup.content_width
    titles = text_block_rows(s.titles, "titles", looks, rules, first.title, first.effective_rule, width)
    foot = text_block_rows(s.footnotes, "footnotes", looks, rules, first.footnote, first.effective_rule, width)
    fnp = text_block_rows(s.footnote_page, "footnote_page", looks, rules, first.footnote, first.effective_rule, width)

    out = ['<div class="clinify-preview" style="font-family:sans-serif">']
    for r in renderers:
        out.append(
            '<div style="margin:0 0 8px 0">clinify table — %d rows, %d planned pages, %d displayed columns</div>'
            % (r.data.n_rows, len(r.plan), len(set(c for cols in r.sets for c in cols)))
        )
    if pages is None:
        limit = D.options.get("preview_pages")
        wanted = list(range(1, min(limit, numpages) + 1))
    else:
        wanted = sorted(set(int(p) for p in pages if 1 <= int(p) <= numpages))

    def wrap(page_no: int, inner: str) -> str:
        h = _Html(setup, page_no, numpages)
        return h.sheet(_block_html(h, titles) + '<div style="margin:12px 0">' + inner + "</div>" + _block_html(h, foot))

    page_no = 0
    if has_fnp:
        page_no = 1
        if 1 in wanted:
            h = _Html(setup, 1, numpages)
            out.append(wrap(1, _block_html(h, fnp)))
    for r in renderers:
        for planned in r.plan:
            page_no += 1
            if page_no not in wanted:
                continue
            h = _Html(setup, page_no, numpages)
            grid = r.page_grid(planned)
            body = []
            if grid.label_row is not None:
                body.append(h.row(grid.label_row))
            body.extend(h.row(row) for row in grid.header_rows)
            auto = r.auto_starts
            for k, row in enumerate(grid.body_rows):
                extra = ""
                if auto is not None and k > 0 and auto[row.data_row]:
                    extra = ";border-top:1px dashed #999999"
                body.append(h.row(row, extra))
            if grid.caption_row is not None:
                body.append(h.row(grid.caption_row))
            inner = h.table(grid.widths_twips, "".join(body), grid.align)
            if auto is not None:
                inner = ('<div style="font-size:11px;color:#666666;margin:0 0 4px 0">page breaks chosen by Word; '
                         "groups kept together</div>") + inner
            out.append(wrap(page_no, inner))
    if pages is None and numpages > len(wanted):
        out.append("<div>… %d more pages not shown (set clinify.options preview_pages)</div>" % (numpages - len(wanted)))
    out.append("</div>")
    return "".join(out)
