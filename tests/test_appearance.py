"""Appearance API (spec 02, 09 §9.2 "Appearance")."""

import pytest

import clinify as c
from docx_util import frame
from clinify import Look, Rule
from clinify.render.grid import TableRenderer


@pytest.fixture
def df():
    return frame(
        {
            "rowtype": ["category", "stat", "stat", "category", "stat"],
            "flag": ["", "Y", "", "", "Y"],
            "a": ["A1", "a2", "a3", "A4", "a5"],
            "b": ["1", "2", "3", "4", "5"],
        }
    )


def grids(ct, setup=None):
    r = TableRenderer(ct.spec, setup or c.PageSetup())
    out = []
    for page in r.plan:
        g = r.page_grid(page)
        out.append((g, list(g.body_rows)))
    return out


def body_look(ct, row, col_index, page=0):
    return grids(ct)[page][1][row].cells[col_index].look


def test_look_validation():
    assert Look(color="1f2a3b").color == "#1F2A3B"
    for bad in (dict(size=0), dict(size=9.3), dict(color="red"), dict(align="middle"),
                dict(valign="center"), dict(space_above=-1), dict(font="")):
        with pytest.raises(ValueError):
            Look(**bad)
    with pytest.raises(TypeError):
        Look(bold="yes")
    lk = Look(bold=True).merged_over(Look(bold=False, italic=True))
    assert lk.bold is True and lk.italic is True


def test_rule_validation_and_rounding():
    assert Rule(0.3).width == 0.25
    assert Rule(1.06).width == 1.0
    assert Rule(1.07).width == 1.125
    with pytest.raises(ValueError):
        Rule(0.1)
    with pytest.raises(ValueError):
        Rule(13)
    with pytest.raises(ValueError):
        Rule(1, style="wavy")
    assert Rule(1, "666666").color == "#666666"


def test_house_defaults(df):
    ct = c.clintable(df)
    g, body = grids(ct)[0]
    lk = body[0].cells[0].look
    assert (lk.font, lk.size, lk.align, lk.valign, lk.space_left) == ("Courier New", 9, "left", "middle", 5)
    hdr = g.header_rows[0].cells[0]
    assert hdr.look.valign == "bottom"
    assert hdr.rule_above == Rule(1, "#666666") and hdr.rule_below == Rule(1, "#666666")


def test_column_beats_part_whichever_first(df):
    for ct in (
        c.clintable(df).clin_column_style(a=Look(align="right")).clin_part_style(body=Look(align="center")),
        c.clintable(df).clin_part_style(body=Look(align="center")).clin_column_style(a=Look(align="right")),
    ):
        assert body_look(ct, 0, 2).align == "right"
        assert body_look(ct, 0, 3).align == "center"


def test_row_style_beats_both(df):
    ct = (
        c.clintable(df)
        .clin_row_style("rowtype", {"category": Look(bold=True, align="left")}, drop=True)
        .clin_column_style(a=Look(align="right", bold=False))
        .clin_part_style(body=Look(align="center"))
    )
    assert ct.pages()[0].columns == ("flag", "a", "b")
    assert body_look(ct, 0, 1).bold is True and body_look(ct, 0, 1).align == "left"
    assert body_look(ct, 1, 1).bold is False and body_look(ct, 1, 1).align == "right"


def test_row_style_look_uses_notempty_and_columns(df):
    ct = c.clintable(df).clin_row_style("flag", Look(italic=True), columns=["b"])
    assert body_look(ct, 1, 3).italic is True
    assert body_look(ct, 1, 2).italic is False
    assert body_look(ct, 0, 3).italic is False


def test_row_style_follows_row_across_pages(df):
    ct = c.clintable(df).clin_row_style("rowtype", {"category": Look(bold=True)}).clin_page_by(max_rows=2)
    gs = grids(ct)
    assert [r.cells[0].look.bold for _, rows in gs for r in rows] == [True, False, False, True, False]


def test_part_style_refines_and_resets(df):
    ct = c.clintable(df).clin_part_style(body=Look(bold=True)).clin_part_style(body=Look(italic=True))
    lk = body_look(ct, 0, 0)
    assert lk.bold is True and lk.italic is True
    ct2 = ct.clin_part_style(body=Look(underline=True), reset=True)
    lk = body_look(ct2, 0, 0)
    assert lk.bold is False and lk.underline is True


def test_header_levels_and_apply_to(df):
    ct = (
        c.clintable(df)
        .clin_column_headers(a=["Span", "A"], b=["Span", "B"])
        .clin_part_style(header={1: Look(bold=True)})
        .clin_column_style(a=Look(italic=True), apply_to="header")
        .clin_column_style(b=Look(underline=True), apply_to="both")
    )
    g, body = grids(ct)[0]
    top = g.header_rows[0].cells
    bottom = g.header_rows[1].cells
    span = [cell for cell in top if cell.text == "Span"][0]
    assert span.look.bold is True and span.look.italic is False and span.look.underline is False
    by_text = {cell.text: cell for cell in bottom}
    assert by_text["A"].look.italic is True and by_text["A"].look.bold is False
    assert by_text["B"].look.underline is True
    assert body[0].cells[2].look.italic is False
    assert body[0].cells[3].look.underline is True


def test_header_level_out_of_range_warns(df):
    ct = c.clintable(df).clin_part_style(header={3: Look(bold=True)})
    with pytest.warns(UserWarning):
        TableRenderer(ct.spec, c.PageSetup())


def test_clindoc_only_text_parts(df):
    d = c.clindoc(c.clintable(df), c.clintable(df))
    d2 = d.clin_part_style(titles=Look(bold=True), footnotes={2: Look(italic=True)})
    assert d2.spec.part_styles["footnotes"].keyed[2].italic is True
    with pytest.raises(ValueError):
        d.clin_part_style(body=Look(bold=True))
    with pytest.raises(ValueError):
        d.clin_rules(under_header=None)
    assert d.clin_rules(under_titles=Rule(1)).spec.rules["under_titles"] == Rule(1)


def test_rules_by_position(df):
    ct = c.clintable(df).clin_rules(end_of_body=Rule(2), above_header=None).clin_group_by("rowtype", when="notempty")
    for g, body in grids(ct):
        assert all(cell.rule_below == Rule(2) for cell in body[-1].cells)
        assert all(cell.rule_below is None for row in body[:-1] for cell in row.cells)
        assert g.header_rows[0].cells[0].rule_above is None
        assert g.label_row.cells[0].rule_below == Rule(1)


def test_header_top_rule_absent_with_label(df):
    g, _ = grids(c.clintable(df).clin_group_by("rowtype", when="notempty"))[0]
    assert all(cell.rule_above is None for cell in g.header_rows[0].cells)
    g, _ = grids(c.clintable(df))[0]
    assert all(cell.rule_above == Rule(1, "#666666") for cell in g.header_rows[0].cells)


def test_house_style_registration(df):
    house = c.HouseStyle().with_parts(table=Look(font="Arial", size=8)).with_rules(end_of_body=Rule(0.75))
    house = house.with_columns(b=Look(align="right"))
    with c.options.using(house_style=house):
        ct = c.clintable(df)
    lk = body_look(ct, 0, 3)
    assert (lk.font, lk.size, lk.align, lk.valign) == ("Arial", 8, "right", "middle")
    g, body = grids(ct)[0]
    assert body[-1].cells[0].rule_below == Rule(0.75)
    assert g.header_rows[0].cells[0].rule_below == Rule(1, "#666666")
    assert body_look(c.clintable(df), 0, 0).font == "Courier New"
    ct2 = c.clintable(df).clin_house_style(house)
    assert body_look(ct2, 0, 0).font == "Arial"


def test_spanner_rule_variants():
    df = frame({k: ["v"] for k in ("p", "q", "r", "s")})
    base = c.clintable(df).clin_column_headers(p=["Solo", "P"], q=["Pair", "Q"], r=["Pair", "R"], s="S")

    def top_rules(ct):
        g, _ = grids(ct)[0]
        return {cell.text: cell.rule_below for cell in g.header_rows[0].cells}

    assert top_rules(base) == {"Solo": Rule(1), "Pair": Rule(1), "": None}
    assert top_rules(base.clin_spanner_rule()) == {"Solo": None, "Pair": Rule(1), "": None}
    assert top_rules(base.clin_spanner_rule(border=False))["Pair"] is None
    assert top_rules(base.clin_spanner_rule(border=Rule(2, style="double")))["Pair"] == Rule(2, style="double")
    assert top_rules(base.clin_rules(under_spanners=None))["Solo"] is None


def test_spacing_functions_override_looks():
    df = frame({"g": ["a", "a", "b", "b"], "v": ["1", "2", "3", "4"]})
    ct = c.clintable(df).clin_group_pad("g", size=9).clin_header_pad(rule_to_body=6)
    _, body = grids(ct)[0]
    assert [r.cells[0].margin_top for r in body] == [6, 0, 9, 0]  # exactly size (Q23)
    ct2 = ct.clin_part_style(body=Look(space_above=2))
    _, body = grids(ct2)[0]
    assert [r.cells[0].margin_top for r in body] == [6, 2, 11, 2]
    ct3 = c.clintable(df).clin_group_pad("g", when="notempty")
    _, body = grids(ct3)[0]
    assert [r.cells[0].margin_top for r in body] == [0, 9, 9, 9]


def test_header_margins_and_pad():
    df = frame({"a": ["1"], "b": ["2"]})
    one = c.clintable(df)
    g, _ = grids(one)[0]
    assert [(x.margin_top, x.margin_bottom) for x in g.header_rows[0].cells] == [(9, 9), (9, 9)]
    three = one.clin_column_headers(a=["X", "Y", "A"], b=["X", "Y", "B"])
    g, _ = grids(three)[0]
    assert [(r.cells[0].margin_top, r.cells[0].margin_bottom) for r in g.header_rows] == [(9, 5), (5, 5), (5, 9)]
    padded = three.clin_header_pad(above=2, rows=[2]).clin_header_pad(below=1)
    g, _ = grids(padded)[0]
    assert [(r.cells[0].margin_top, r.cells[0].margin_bottom) for r in g.header_rows] == [(9, 1), (2, 1), (5, 1)]


def test_grid_rows_carry_rules_below_to_cells_beneath():
    """03 §3.5.1 step 5 (Q22): a rule between two rows is also the `rule_above` of the cells directly
    beneath it over the same columns; outer-edge rules are not copied."""
    df = frame({"a": ["1", "2"], "b": ["3", "4"], "c": ["5", "6"]})
    ct = (c.clintable(df).clin_column_headers(a="A", b=["Span", "B"], c=["Span", "C"])
          .clin_rules(end_of_body=c.Rule(1)))
    r = TableRenderer(ct.spec, c.PageSetup())
    g = r.page_grid(r.plan[0])
    rows = list(g.rows)
    spanner, bottom, first, last = rows[0], rows[1], rows[2], rows[3]
    assert [x.text for x in spanner.cells] == ["", "Span"]
    assert [x.rule_below for x in spanner.cells] == [None, c.Rule(1)]
    assert [x.rule_above for x in bottom.cells] == [None, c.Rule(1), c.Rule(1)]
    grey = c.Rule(1, "#666666")
    assert all(x.rule_below == grey for x in bottom.cells)
    assert all(x.rule_above == grey for x in first.cells)
    assert all(x.rule_above is None and x.rule_below == c.Rule(1) for x in last.cells)
