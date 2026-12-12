"""HTML preview (spec 07, 09 §9.2)."""

from html.parser import HTMLParser

import pytest

import clinify as c
from docx_util import frame
from cases import build_alt, build_demog, build_listing


class _Collect(HTMLParser):
    VOID = {"col"}

    def __init__(self):
        super().__init__()
        self.stack, self.cells, self.spans, self.ok = [], [], [], True
        self._td = None

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            self.stack.append(tag)
        if tag == "td":
            self._td = []
            self.spans.append(dict(attrs).get("colspan"))

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            self.ok = False
        if tag == "td":
            self.cells.append("".join(self._td))
            self._td = None

    def handle_data(self, data):
        if self._td is not None:
            self._td.append(data)


def parse(h):
    p = _Collect()
    p.feed(h)
    p.close()
    assert p.ok and not p.stack
    return p


def test_listing_preview(inputs_dir):
    h = build_listing(inputs_dir)._repr_html_()
    p = parse(h)
    assert h.count("outline:1px solid") == 3
    assert "37 more pages not shown" in h
    assert "Page 1 of 40" in p.cells and "Page 3 of 40" in p.cells
    assert "CDISC01-0001" in p.cells and "NAUSEA" in p.cells
    assert "<style" not in h and "<script" not in h
    assert "margin:0 auto" in h


def test_alt_preview_footnote_page_first(inputs_dir):
    h = build_alt(inputs_dir).to_html([1, 2])
    p = parse(h)
    assert p.cells.index("Footnote page line 1") < p.cells.index("Group A")
    assert "Page 2 of 11" in p.cells and "Caption one" in p.cells
    assert "more pages" not in h


def test_demog_preview_auto_page(inputs_dir):
    h = build_demog(inputs_dir)._repr_html_()
    p = parse(h)
    assert "page breaks chosen by Word" in h
    assert "1px dashed" in h
    assert "2" in [s for s in p.spans if s]
    assert "Placebo\n(N=86)" in p.cells


def test_defaults_left_and_escaping():
    df = frame({"a": ["<b>&x"], "b": ["{PAGE}"]})
    ct = c.clintable(df).clin_add_titles(["T {PAGE}/{NUMPAGES}"])
    h = ct._repr_html_()
    p = parse(h)
    assert "&lt;b&gt;&amp;x" in h
    assert "T 1/1" in p.cells and "{PAGE}" in p.cells
    assert "margin:0;" in h


def test_preview_pages_option(inputs_dir):
    with c.options.using(preview_pages=1):
        h = build_listing(inputs_dir)._repr_html_()
    assert h.count("outline:1px solid") == 1
