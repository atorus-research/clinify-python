"""Document structure (spec 06, 09 §9.2 "Document structure", "Page numbers", "Multi-table")."""

import io
import os
import zipfile
import xml.etree.ElementTree as ET

import pytest

import clinify as c
from cases import BUILDERS, CASE_PAGE, build_alt, build_demog, build_listing
from docx_util import frame, W, a, body_tables, cells, parts, rows, text_of, write, xml

PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"


@pytest.fixture
def small():
    return frame({"a": ["1", "2", "3"], "b": ["x", "y", "z"], "c": ["p", "q", "r"], "d": ["", "", ""]})


# -- package ----------------------------------------------------------------------


def test_package_parts_and_relationships(small):
    data = write(c.clintable(small))
    zf = zipfile.ZipFile(io.BytesIO(data))
    assert zf.namelist() == [
        "[Content_Types].xml", "_rels/.rels", "docProps/core.xml", "word/document.xml", "word/styles.xml",
        "word/settings.xml", "word/header1.xml", "word/footer1.xml", "word/_rels/document.xml.rels",
    ]
    for info in zf.infolist():
        assert info.date_time == (1980, 1, 1, 0, 0, 0)
        assert info.compress_type == zipfile.ZIP_DEFLATED
        ET.fromstring(zf.read(info.filename))
    ct = ET.fromstring(zf.read("[Content_Types].xml"))
    over = {o.get("PartName"): o.get("ContentType") for o in ct}
    assert over["/word/header1.xml"].endswith("wordprocessingml.header+xml")
    rels = ET.fromstring(zf.read("word/_rels/document.xml.rels"))
    ids = {r.get("Id"): r.get("Target") for r in rels.iter(PKG + "Relationship")}
    assert ids["rIdH1"] == "header1.xml" and ids["rIdF1"] == "footer1.xml"
    hdr = ET.fromstring(zf.read("word/header1.xml"))
    assert hdr.find(W + "p") is not None  # no titles: one empty paragraph
    core = zf.read("docProps/core.xml").decode()
    assert "creator" not in core


def assert_single_final_section(root):
    """One section, whose properties are the body's last child (ECMA-376 Part 1 §17.6.17).

    A ``w:sectPr`` inside a paragraph's ``w:pPr`` ends a section at that paragraph (§17.6.18), so
    one there would leave an empty final section with Word's default page: the extra portrait
    US Letter page of the Word check of 2026-12-12.
    """
    body = root.find(W + "body")
    children = list(body)
    assert children[-1].tag == W + "sectPr"
    assert children[-2].tag == W + "p"  # the final paragraph, after the last table
    assert len(list(root.iter(W + "sectPr"))) == 1
    assert root.find(f".//{W}pPr/{W}sectPr") is None


def test_single_final_section(small):
    for x in (c.clintable(small), c.clintable(small).clin_page_by(max_rows=2).clin_add_footnote_page(["N"])):
        root = xml(write(x))
        assert_single_final_section(root)
        final_p = list(root.find(W + "body"))[-2]
        assert final_p.find(f".//{W}br") is None  # no page break after the last table


def test_defaults_left_aligned_letter(small):
    root = xml(write(c.clintable(small)))
    tbl = body_tables(root)[0]
    assert a(tbl.find(f"{W}tblPr/{W}jc"), "val") == "left"
    widths = [int(a(g, "w")) for g in tbl.iter(W + "gridCol")]
    assert widths == [3240] * 4
    assert a(tbl.find(f"{W}tblPr/{W}tblW"), "w") == "12960"
    sect = root.find(f"{W}body/{W}sectPr")
    pg = sect.find(W + "pgSz")
    assert (a(pg, "w"), a(pg, "h"), a(pg, "orient")) == ("15840", "12240", "landscape")
    mar = sect.find(W + "pgMar")
    assert [a(mar, k) for k in ("top", "right", "bottom", "left", "header", "footer", "gutter")] == \
        ["1440"] * 4 + ["720", "720", "0"]


def test_write_to_path_is_atomic(tmp_path, small):
    p = tmp_path / "t.docx"
    c.write_clindoc(c.clintable(small), p)
    c.clintable(small).write_clindoc(str(p))
    assert zipfile.is_zipfile(p)
    assert [f for f in os.listdir(tmp_path)] == ["t.docx"]
    bad = c.clintable(small).clin_col_widths(a=1.0)  # leaves nothing for b, c, d (answer to Q-2)
    with pytest.raises(c.ClinifyError):
        c.write_clindoc(bad, tmp_path / "bad.docx")
    assert sorted(os.listdir(tmp_path)) == ["t.docx"]


def test_file_object_not_closed(small):
    buf = io.BytesIO()
    c.write_clindoc(c.clintable(small), buf, compresslevel=1)
    assert not buf.closed
    with pytest.raises(ValueError):
        c.write_clindoc(c.clintable(small), io.BytesIO(), compresslevel=12)


def test_escaping_and_invalid_chars():
    df = frame({"a": ["<b>&\"x\"\x01", "  two  spaces"]})
    root = xml(write(c.clintable(df)))
    texts = [t.text for t in root.iter(W + "t")]
    assert '<b>&"x"' in texts and "  two  spaces" in texts


def test_too_many_columns():
    df = frame({f"c{i}": ["x"] for i in range(64)})
    with pytest.raises(c.ClinifyError, match="clin_alt_pages"):
        write(c.clintable(df))


# -- the cases ------------------------------------------------------------------------


@pytest.fixture(scope="module")
def case_docs(inputs_dir):
    return {name: write(b(inputs_dir), CASE_PAGE) for name, b in BUILDERS.items()}


def test_case_page_setup_and_alignment(case_docs):
    for name, data in case_docs.items():
        root = xml(data)
        sect = root.find(f"{W}body/{W}sectPr")
        pg = sect.find(W + "pgSz")
        assert (a(pg, "w"), a(pg, "h")) == ("16838", "11906")
        mar = sect.find(W + "pgMar")
        assert [a(mar, k) for k in ("top", "left", "header", "footer")] == ["1417", "1417", "705", "705"]
        assert_single_final_section(root)
        for tbl in body_tables(root):
            assert a(tbl.find(f"{W}tblPr/{W}jc"), "val") == "center"


def _grid(tbl):
    return [int(a(g, "w")) for g in tbl.iter(W + "gridCol")]


def test_case_widths(case_docs):
    t = body_tables(xml(case_docs["listing"]))
    assert len(t) == 40
    assert _grid(t[0]) == [2801, 3501, 1400, 1400, 1400, 1120, 2381]
    alt = body_tables(xml(case_docs["alt"]))
    assert len(alt) == 11  # footnote page + 10 planned pages
    assert _grid(alt[1]) == [1400, 2801, 3267, 3267, 3269]
    assert _grid(alt[2]) == [1400, 2801, 4901, 4902]
    demog = body_tables(xml(case_docs["demog"]))
    assert _grid(demog[0]) == [2381, 4201, 2465, 2465, 2465]
    for tbl in demog + alt + t:
        assert int(a(tbl.find(f"{W}tblPr/{W}tblW"), "w")) == sum(_grid(tbl))


def _is_header(tr):
    return tr.find(f"{W}trPr/{W}tblHeader") is not None


def test_demog_rows(case_docs):
    tbl = body_tables(xml(case_docs["demog"]))[0]
    trs = rows(tbl)
    head = [tr for tr in trs if _is_header(tr)]
    body = [tr for tr in trs if not _is_header(tr)]
    assert len(head) == 2 and len(body) == 17
    for tr in head:
        assert tr.find(f"{W}trPr/{W}cantSplit") is not None
    no_keep = [i + 1 for i, tr in enumerate(body) if tr.find(f".//{W}keepNext") is None]
    assert no_keep == [3, 7, 11, 17]
    assert all(tr.find(f"{W}trPr/{W}cantSplit") is not None for tr in body)
    # spanner rule only on "Xanomeline"; header-top rule grey on the first header row
    ruled = [text_of(tc) for tc in cells(head[0]) if tc.find(f".//{W}tcBorders/{W}bottom") is not None]
    assert ruled == ["Xanomeline"]
    assert all(a(tc.find(f".//{W}tcBorders/{W}top"), "color") == "666666" for tc in cells(head[0]))
    # margins: header 180/100 then 100/180; body: rule_to_body 120 on row 1, pad 180 (exactly size, Q23) on group starts
    assert [(a(tc.find(f".//{W}tcMar/{W}top"), "w"), a(tc.find(f".//{W}tcMar/{W}bottom"), "w")) for tc in cells(head[0])][0] == ("180", "100")
    assert [(a(tc.find(f".//{W}tcMar/{W}top"), "w"), a(tc.find(f".//{W}tcMar/{W}bottom"), "w")) for tc in cells(head[1])][0] == ("100", "180")
    tops = []
    for tr in body:
        m = cells(tr)[0].find(f".//{W}tcMar/{W}top")
        tops.append(None if m is None else a(m, "w"))
    assert tops == ["120", None, None, "180", None, None, None, "180", None, None, None, "180"] + [None] * 5
    # centred header text and centred pbo/low/high body text
    assert all(a(tc.find(f".//{W}jc"), "val") == "center" for tc in cells(head[1]))
    jc = [None if tc.find(f".//{W}jc") is None else a(tc.find(f".//{W}jc"), "val") for tc in cells(body[0])]
    assert jc == [None, None, "center", "center", "center"]
    assert " 7 (79.5%)" in [t.text for t in tbl.iter(W + "t")]
    assert body[0].find(f".//{W}spacing") is not None and a(body[0].find(f".//{W}spacing"), "after") == "4"


def test_listing_rules(case_docs):
    tbl = body_tables(xml(case_docs["listing"]))[0]
    trs = rows(tbl)
    label = trs[0]
    assert text_of(label) == "CDISC01-0001"
    assert a(label.find(f".//{W}tcBorders/{W}bottom"), "color") == "000000"
    assert _is_header(label) and a(label.find(f".//{W}gridSpan"), "val") == "7"
    head1 = trs[1]
    # label present: no grey header-top rule; the black label rule is repeated on top (Q-9)
    assert all(a(tc.find(f".//{W}tcBorders/{W}top"), "color") == "000000" for tc in cells(head1))
    ruled = [text_of(tc) for tc in cells(head1) if tc.find(f".//{W}tcBorders/{W}bottom") is not None]
    assert ruled == ["Treatment", "Adverse Event", "Dates"]
    assert all(a(tc.find(f".//{W}tcBorders/{W}bottom"), "color") == "666666" for tc in cells(trs[2]))
    # Q-9: the under-spanner rule also on top of the cells under the spanned columns only, the
    # under-header rule on top of every cell of the first body row
    under = [text_of(tc) for tc in cells(trs[2]) if tc.find(f".//{W}tcBorders/{W}top") is not None]
    assert under == ["Arm", "Term", "Start", "End"]
    assert all(a(tc.find(f".//{W}tcBorders/{W}top"), "color") == "666666" for tc in cells(trs[3]))
    assert all(tc.find(f".//{W}tcBorders") is None for tr in trs[4:] for tc in cells(tr))
    assert a(label.find(f".//{W}tcMar/{W}top"), "w") == "180" and a(label.find(f".//{W}tcMar/{W}bottom"), "w") == "100"


def test_alt_row_heights_and_footnote_page(case_docs):
    root = xml(case_docs["alt"])
    tbls = body_tables(root)
    fnp = tbls[0]
    assert text_of(fnp) == "Footnote page line 1LeftRight"
    assert a(rows(fnp)[0].find(f".//{W}tcBorders/{W}top"), "color") == "000000"
    body_children = list(root.find(W + "body"))
    assert body_children[0].tag == W + "tbl" and body_children[1].find(f".//{W}br") is not None
    trs = rows(tbls[1])
    heights = [(a(h, "val"), a(h, "hRule")) for tr in trs for h in tr.iter(W + "trHeight")]
    assert heights[0] == ("460", "exact")  # label
    assert heights[1:13] == [("280", "exact")] * 12  # body (header has no pitch)
    assert heights[13] == ("380", "exact")  # caption
    assert text_of(trs[-1]) == "Caption one"
    assert a(trs[-1].find(f".//{W}tcMar/{W}top"), "w") == "100"
    seps = [p for p in root.find(W + "body").findall(W + "p") if p.find(f".//{W}br") is not None]
    assert len(seps) == 10


def test_titles_and_fields(case_docs):
    for name, data in case_docs.items():
        hdr = xml(data, "word/header1.xml")
        tbl = hdr.find(W + "tbl")
        assert list(hdr)[-1] is tbl  # nothing after the table
        assert _grid(tbl) == [7002, 7002]
        first = rows(tbl)[0]
        assert len(cells(first)) == 2
        instr = [f.get(W + "instr") for f in first.iter(W + "fldSimple")]
        assert instr == [" PAGE ", " NUMPAGES "]
        assert a(cells(first)[1].find(f".//{W}jc"), "val") == "right"
        ftr = xml(data, "word/footer1.xml")
        assert a(rows(ftr.find(W + "tbl"))[0].find(f".//{W}tcBorders/{W}top"), "color") == "000000"
    numpages = {n: [f.find(f".//{W}t").text for f in xml(d, "word/header1.xml").iter(W + "fldSimple")][-1]
                for n, d in case_docs.items()}
    assert numpages == {"demog": "1", "alt": "11", "listing": "40"}


def test_every_cell_has_paragraph(case_docs):
    for data in case_docs.values():
        for part in ("word/document.xml", "word/header1.xml", "word/footer1.xml"):
            root = xml(data, part)
            for tc in root.iter(W + "tc"):
                assert list(tc)[-1].tag == W + "p"
            for tr in root.iter(W + "tr"):
                assert len(cells(tr)) <= 63


def test_polars_byte_identical(inputs_dir):
    pytest.importorskip("polars")
    for name, b in BUILDERS.items():
        x = parts(write(b(inputs_dir), CASE_PAGE))["word/document.xml"]
        y = parts(write(b(inputs_dir, "polars"), CASE_PAGE))["word/document.xml"]
        assert x == y, name


# -- header_leading ---------------------------------------------------------------------


def test_header_leading(small):
    ct = c.clintable(small).clin_column_headers(a=["Top", "A"]).clin_add_titles(["T"])
    root = xml(write(ct))
    assert not [s for s in root.iter(W + "spacing") if a(s, "line")]
    ct2 = ct.clin_row_height(header_leading=0.8, unit="in")
    ct2 = ct2.clin_row_height(body=0.2)
    root = xml(write(ct2))
    tbl = body_tables(root)[0]
    head = [tr for tr in rows(tbl) if _is_header(tr)]
    lines = [(a(s, "line"), a(s, "lineRule")) for s in root.iter(W + "spacing") if a(s, "line")]
    assert lines == [("192", "auto")] * sum(len(cells(tr)) for tr in head)
    hdr = xml(write(ct2), "word/header1.xml")
    assert not [s for s in hdr.iter(W + "spacing") if a(s, "line")]


# -- page numbers (Q20) -----------------------------------------------------------------


def test_page_number_fields_independent_of_defaults(small):
    def f(x, **kw):
        return x.clin_part_style(titles=c.Look(bold=True))

    def g(x, **kw):
        return x.clin_part_style(footnotes=c.Look(italic=True))

    with c.options.using(titles=f, footnotes=g):
        ct = c.clintable(small)
    ct = ct.clin_add_titles(["Page {PAGE} of {NUMPAGES}"]).clin_add_footnotes(["{PAGE}"])
    ct = ct.clin_column_headers(a="{PAGE}")
    data = write(ct)
    for part in ("word/header1.xml", "word/footer1.xml"):
        assert len(list(xml(data, part).iter(W + "fldSimple"))) >= 1
    doc = xml(data)
    assert not list(doc.iter(W + "fldSimple"))
    assert "{PAGE}" in [t.text for t in doc.iter(W + "t")]
    base = {k: v for k, v in parts(data).items() if k != "docProps/core.xml"}
    once = {k: v for k, v in parts(write(c.clin_replace_pagenums(ct))).items() if k != "docProps/core.xml"}
    twice = {k: v for k, v in parts(write(ct.clin_replace_pagenums().clin_replace_pagenums())).items() if k != "docProps/core.xml"}
    assert base == once == twice


def test_multi_table_document(small):
    t1 = c.clintable(small).clin_page_by(max_rows=2)
    t2 = c.clintable(small)
    d = c.clindoc(t1, t2).clin_add_titles([("X", "Page {PAGE} of {NUMPAGES}")]).clin_add_footnote_page(["Notes"])
    data = write(d)
    root = xml(data)
    children = list(root.find(W + "body"))
    kinds = [ch.tag.split("}")[1] for ch in children]
    assert kinds == ["tbl", "p", "tbl", "p", "tbl", "p", "tbl", "p", "sectPr"]
    assert text_of(children[0]) == "Notes"
    assert all(ch.find(f".//{W}br") is not None for ch in children[1:-2:2])
    assert_single_final_section(root)
    assert len(list(root.iter(W + "sectPr"))) == 1
    assert root.find(f".//{W}pgNumType") is None
    hdr = xml(data, "word/header1.xml")
    assert [f.find(f".//{W}t").text for f in hdr.iter(W + "fldSimple")] == ["1", "4"]


def test_three_part_and_mixed_lines(small):
    ft = c.new_title_footnote([("L", "C", "R")], "titles")
    hdr = xml(write(c.clintable(small).clin_add_titles(ft=ft)), "word/header1.xml")
    assert _grid(hdr.find(W + "tbl")) == [4320, 4320, 4320]
    ft2 = c.new_title_footnote([("L", "C", "R"), ("a", "b"), "one"], "titles")
    hdr = xml(write(c.clintable(small).clin_add_titles(ft=ft2)), "word/header1.xml")
    assert len(_grid(hdr.find(W + "tbl"))) == 6


def test_rule_markup(small):
    ct = c.clintable(small).clin_rules(end_of_body=c.Rule(12, "#FF0000", "double"), under_header=c.Rule(0.25, style="dotted"))
    root = xml(write(ct))
    tbl = body_tables(root)[0]
    last = rows(tbl)[-1]
    b = cells(last)[0].find(f".//{W}tcBorders/{W}bottom")
    assert (a(b, "val"), a(b, "sz"), a(b, "color")) == ("double", "96", "FF0000")
    h = cells(rows(tbl)[0])[0].find(f".//{W}tcBorders/{W}bottom")
    assert (a(h, "val"), a(h, "sz")) == ("dotted", "2")


def test_look_markup(small):
    ct = c.clintable(small).clin_column_style(
        b=c.Look(font="Arial", size=10, bold=True, italic=True, underline=True, color="#112233",
                 fill="#EEEEEE", align="right", indent=3, space_left=2, wrap=False)
    )
    tbl = body_tables(xml(write(ct)))[0]
    tc = cells(rows(tbl)[1])[1]
    s = ET.tostring(tc).decode()
    for frag in ('w:ascii="Arial"', "<ns0:b />", "<ns0:i />", 'w:val="single"', 'w:val="112233"',
                 'w:fill="EEEEEE"', "noWrap", 'w:val="right"', 'w:left="60"', 'w:sz w:val="20"'.replace(" w:val", "")):
        pass
    assert tc.find(f".//{W}rFonts") is not None and a(tc.find(f".//{W}rFonts"), "ascii") == "Arial"
    assert tc.find(f".//{W}b") is not None and tc.find(f".//{W}i") is not None
    assert a(tc.find(f".//{W}u"), "val") == "single"
    assert a(tc.find(f".//{W}color"), "val") == "112233"
    assert a(tc.find(f".//{W}sz"), "val") == "20"
    assert a(tc.find(f".//{W}shd"), "fill") == "EEEEEE"
    assert tc.find(f".//{W}noWrap") is not None
    assert a(tc.find(f".//{W}jc"), "val") == "right"
    assert a(tc.find(f".//{W}ind"), "left") == "60"
    assert a(tc.find(f".//{W}tcMar/{W}left"), "w") == "40"
    assert s


# -- document titles use the library default pitches (answer to Q-5) ---------------------------


def test_clindoc_titles_use_default_pitches():
    import re

    df = frame({"a": ["1", "2"], "b": ["x", "y"]})
    tall = c.clintable(df).clin_row_height(title=30, footnote=40, rule="exact")
    plain = c.clintable(df)

    def heights(x):
        p = parts(write(x.clin_add_titles(["T"]).clin_add_footnotes(["F"])))
        return [re.findall(r"<w:trHeight[^>]*>", p[n].decode()) for n in ("word/header1.xml", "word/footer1.xml")]

    # one table: the document's titles are the table's, with the table's pitches
    assert heights(tall) == [['<w:trHeight w:val="600" w:hRule="exact"/>'], ['<w:trHeight w:val="800" w:hRule="exact"/>']]
    # several tables: the document's own titles use the library defaults, whatever the tables set
    assert heights(c.clindoc(tall, tall)) == heights(c.clindoc(plain, plain))
    assert heights(c.clindoc(tall, plain)) == [[], []]
    assert c.clindoc(tall, tall).spec.pitch == c.clintable(df).spec.pitch
    # the preview follows the same rule
    html_doc = c.clindoc(tall, tall).clin_add_titles(["T"]).to_html()
    html_plain = c.clindoc(plain, plain).clin_add_titles(["T"]).to_html()
    assert html_doc.split("clinify table")[-1] == html_plain.split("clinify table")[-1]


def _sides(tr):
    out = []
    for tc in cells(tr):
        b = tc.find(f".//{W}tcBorders")
        out.append(tuple(sorted(x.tag[len(W):] for x in b)) if b is not None else ())
    return out


def test_between_row_rules_on_both_sides(small):
    """06 §6.6 (Q22, our Q-9): a rule with a row beneath it in the same table is written, identically,
    as the bottom border of the upper cells and the top border of the cells beneath (R1 variant C)."""
    red = c.Rule(2, "#FF0000")
    ct = c.clintable(small).clin_rules(end_of_body=red)
    tbl = body_tables(xml(write(ct)))[0]
    trs = rows(tbl)
    head, first, last = trs[0], trs[1], trs[-1]
    assert _sides(head) == [("bottom", "top")] * len(cells(head))  # above_header + under_header
    assert _sides(first) == [("top",)] * len(cells(first))
    for x, y in zip(cells(head), cells(first)):
        assert ET.tostring(x.find(f".//{W}tcBorders/{W}bottom")).replace(b"bottom", b"top") == \
            ET.tostring(y.find(f".//{W}tcBorders/{W}top"))
    assert all(s == () for tr in trs[2:-1] for s in _sides(tr))
    assert _sides(last) == [("bottom",)] * len(cells(last))  # nothing beneath: one side only
    # with a caption, end_of_body is carried onto it unless the caption has above_caption
    grouped = frame({"g": ["G"] * 3, "cap": ["Cap"] * 3, "a": ["1", "2", "3"], "b": ["x", "y", "z"]})
    ct = c.clintable(grouped).clin_group_by("g", caption_by="cap").clin_rules(end_of_body=red)
    trs = rows(body_tables(xml(write(ct)))[0])
    assert text_of(trs[-1]) == "Cap"
    assert a(trs[-1].find(f".//{W}tcBorders/{W}top"), "color") == "FF0000"
    assert _sides(trs[1]) == [("bottom", "top")] * len(cells(trs[1]))  # label rule carried, no header-top rule
    assert a(trs[1].find(f".//{W}tcBorders/{W}top"), "color") == "000000"
    ct = ct.clin_rules(above_caption=c.Rule(1, "#0000FF"))
    trs = rows(body_tables(xml(write(ct)))[0])
    assert a(trs[-1].find(f".//{W}tcBorders/{W}top"), "color") == "0000FF"


def _border_xml(tc, side):
    el = tc.find(f".//{W}tcBorders/{W}{side}")
    return None if el is None else ET.tostring(el).replace(side.encode(), b"SIDE")


def test_one_rule_per_caption_boundary():
    """06 §6.6: the boundary between the last body row and the caption carries one rule, on both sides.
    `above_caption` wins over `end_of_body` there; `end_of_body` alone is carried onto the caption."""
    grouped = frame({"g": ["G"] * 3, "cap": ["Cap"] * 3, "a": ["1", "2", "3"], "b": ["x", "y", "z"]})
    base = c.clintable(grouped).clin_group_by("g", caption_by="cap")
    red, blue = c.Rule(2, "#FF0000"), c.Rule(1, "#0000FF", "dashed")
    for rules, colour in (({"end_of_body": red, "above_caption": blue}, "0000FF"),
                          ({"above_caption": blue}, "0000FF"),
                          ({"end_of_body": red}, "FF0000")):
        trs = rows(body_tables(xml(write(base.clin_rules(**rules))))[0])
        last, cap = trs[-2], trs[-1]
        assert text_of(cap) == "Cap"
        assert _sides(cap) == [("top",)]
        assert _sides(last) == [("bottom",)] * len(cells(last)), rules
        top = _border_xml(cells(cap)[0], "top")
        assert a(cells(cap)[0].find(f".//{W}tcBorders/{W}top"), "color") == colour
        assert all(_border_xml(tc, "bottom") == top for tc in cells(last)), rules
    # neither rule: nothing on that boundary
    trs = rows(body_tables(xml(write(base.clin_rules(end_of_body=None, above_caption=None))))[0])
    assert _sides(trs[-1]) == [()] and all(s == () for s in _sides(trs[-2]))


def test_outer_edge_rules_one_side(small):
    """06 §6.6: rules on a table's outer edge stay on their one edge (V7 checks them in Word)."""
    ct = c.clintable(small).clin_add_titles(["T1", "T2"]).clin_rules(under_titles=c.Rule(1), end_of_body=c.Rule(1))
    data = write(ct)
    trs = rows(body_tables(xml(data))[0])
    assert _sides(trs[-1]) == [("bottom",)] * len(cells(trs[-1]))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        hdr = ET.fromstring(z.read("word/header1.xml"))
    trs = hdr.find(f"{W}tbl").findall(W + "tr")
    assert [_sides(tr) for tr in trs] == [[()], [("bottom",)]]


def test_carry_rules_partial_cover():
    """A cell beneath is ruled only when every cell above it carries the same rule."""
    from clinify.docx.writer import carry_rules, ruled_spans
    from clinify.render.grid import Cell, GridRow

    look = c.Look()
    r1, r2 = c.Rule(1), c.Rule(1, "#666666")
    upper = GridRow("header", [Cell("a", 2, look, r1), Cell("b", 1, look, None), Cell("c", 2, look, r2)])
    lower = GridRow("header", [Cell(t, 1, look) for t in "vw"] + [Cell("xy", 2, look), Cell("z", 1, look)])
    got = carry_rules(ruled_spans(upper), lower)
    assert [x.rule_above for x in got.cells] == [r1, r1, None, r2]
    # column 2 ("b") is unruled, so the cell over columns 2-3 straddles it and gets nothing; "z" (column 4)
    # is under "c"
    lower2 = GridRow("header", [Cell(t, 1, look) for t in "vwxyz"])
    assert [x.rule_above for x in carry_rules(ruled_spans(upper), lower2).cells] == [r1, r1, None, r2, r2]
    assert ruled_spans(lower) is None and carry_rules(None, lower) is lower
