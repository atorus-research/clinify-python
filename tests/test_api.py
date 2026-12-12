"""Public API behaviour (spec 01, 09 §9.2 "API behaviour" and "Defaults")."""

import warnings

import importlib.util

import pytest

import clinify as c
from docx_util import frame
from clinify.render.grid import header_runs, resolve_merge


@pytest.fixture
def df():
    return frame(
        {
            "g": ["a", "a", "b", "b", "b"],
            "x": [1, 2, 3, 4, 5],
            "y": ["p", "q", "r", "s", "t"],
            "z": [0.5, 1.5, 2.5, 3.5, 4.5],
        }
    )


def test_as_clintable_absent():
    assert not hasattr(c, "as_clintable")


def test_defaults():
    setup = c.clinify_docx_default()
    assert (setup.width, setup.height, setup.orientation) == (15840, 12240, "landscape")
    assert (setup.margin_top, setup.margin_bottom, setup.margin_left, setup.margin_right) == (1440,) * 4
    assert (setup.header, setup.footer) == (720, 720)
    assert c.clin_default_table_width() == 9.0
    assert c.clin_default_table_width(c.PageSetup.a4()) == pytest.approx((16838 - 2880) / 1440)
    assert c.PageSetup.a4() == c.PageSetup(width=16838, height=11906)
    assert c.PageSetup.letter("portrait").width == 12240
    assert c.PageSetup.from_inches(width=11, height=8.5).width == 15840


def test_page_setup_validation():
    with pytest.raises(ValueError):
        c.PageSetup(margin_left=40000)
    with pytest.raises(ValueError):
        c.PageSetup(orientation="sideways")


def test_immutability_and_method_equivalence(df):
    ct = c.clintable(df)
    spec_before = ct.spec
    ct2 = c.clin_page_by(ct, max_rows=2)
    ct3 = ct.clin_page_by(max_rows=2)
    assert ct.spec is spec_before
    assert ct2 is not ct
    assert ct2.data is df and ct3.data is df
    assert [list(p.rows) for p in ct2.pages()] == [list(p.rows) for p in ct3.pages()]
    with pytest.raises(AttributeError):
        ct.foo = 1
    assert len(ct.pages()) == 1


def test_errors(df):
    ct = c.clintable(df)
    with pytest.raises(c.ClinColumnError) as e:
        ct.clin_page_by("nope")
    assert isinstance(e.value, KeyError) and isinstance(e.value, c.ClinifyError)
    assert "'x'" in str(e.value)
    with pytest.raises(ValueError):
        ct.clin_page_by(max_rows=0)
    with pytest.raises(TypeError):
        ct.clin_page_by(max_rows="3")
    with pytest.raises(ValueError):
        ct.clin_group_by("g", when="sometimes")
    with pytest.raises(ValueError):
        ct.clin_alt_pages(["x"], [["x", "y"]])
    with pytest.raises(ValueError):
        ct.clin_alt_pages(["x"], [["y"], ["y", "z"]])
    with pytest.raises(ValueError):
        ct.clin_table_align("middle")
    with pytest.raises(ValueError):
        ct.clin_col_widths(x=1.5)
    with pytest.raises(TypeError):
        c.clin_page_by(df)
    assert issubclass(c.ClinPaginationError, ValueError)


def test_page_by_replaces_earlier(df):
    ct = c.clintable(df, page_by="g")
    assert len(ct.pages()) == 2
    assert "g" not in ct.pages()[0].columns
    ct2 = ct.clin_page_by(max_rows=4)
    assert [list(p.rows) for p in ct2.pages()] == [[0, 1, 2, 3], [4]]
    assert "g" in ct2.pages()[0].columns


def test_group_by_shortcut(df):
    ct = c.clintable(df, group_by="g")
    assert [p.label for p in ct.pages()] == [("a",), ("b",)]


def test_hidden_columns(df):
    ct = c.clintable(df).clin_auto_page("g", drop=True).clin_group_pad("z", drop=True)
    assert ct.pages()[0].columns == ("x", "y")
    assert c.clintable(df).clin_auto_page("g").pages()[0].columns == ("g", "x", "y", "z")


def test_row_limit_with_alt_pages_defaults_to_20():
    df = frame({"k": range(45), "a": range(45), "b": range(45)})
    ct = c.clintable(df).clin_alt_pages(["k"], [["a"], ["b"]])
    assert [len(p.rows) for p in ct.pages()] == [20, 20, 20, 20, 5, 5]
    ct2 = ct.clin_page_by(max_rows=30)
    assert [len(p.rows) for p in ct2.pages()] == [30, 30, 15, 15]


def test_make_grouped_pagenums():
    assert c.make_grouped_pagenums(["a"] * 7 + ["b"] * 3, 5) == [1, 1, 1, 1, 1, 2, 2, 3, 3, 3]
    if importlib.util.find_spec("numpy"):
        import numpy as np

        out = c.make_grouped_pagenums(np.array([1, 1, 2]), 1)
        assert isinstance(out, np.ndarray) and out.tolist() == [1, 2, 3]
    if importlib.util.find_spec("pandas"):
        import pandas as pd

        assert c.make_grouped_pagenums(pd.Series(["x", "x"]), 5) == [1, 1]
    if importlib.util.find_spec("polars"):
        import polars as pl

        assert c.make_grouped_pagenums(pl.Series(["x", "x", "y"]), 5) == [1, 1, 2]
    with pytest.raises(ValueError, match="presorted"):
        c.make_grouped_pagenums(["a", "b", "a"], 2)
    with pytest.raises(ValueError):
        c.make_grouped_pagenums(["a"], 0)


# -- column headers and merging ------------------------------------------------


def test_column_headers_padding_and_depth(df):
    ct = c.clintable(df).clin_column_headers(x=["Top", "X"], y="Y")
    assert ct.header_depth() == 2
    assert ct.spec.header.cells["y"] == ("Y",)
    ct2 = c.clin_column_headers(ct, {"z": ["A", "B", "C"]})
    assert ct2.header_depth() == 3
    with pytest.raises(c.ClinColumnError):
        ct.clin_column_headers(nope="x")
    with pytest.raises(TypeError):
        ct.clin_column_headers(x=3)


@pytest.mark.parametrize(
    "merge,depth,expected",
    [
        (True, 3, (True, True, True)),
        ("all", 2, (True, True)),
        (False, 2, (False, False)),
        ("none", 2, (False, False)),
        ("spanners", 3, (True, True, False)),
        ([1, 2], 3, (True, True, False)),
        ([-3], 3, (True, True, False)),
        ([-1], 3, (False, True, True)),
        ([True, False, True], 3, (True, False, True)),
    ],
)
def test_resolve_merge(merge, depth, expected):
    assert resolve_merge(merge, depth) == expected


@pytest.mark.parametrize("merge", [[1, -2], [0], [4], [True, False], "some"])
def test_merge_validation(merge):
    with pytest.raises(ValueError):
        resolve_merge(merge, 3, strict=True)


def test_header_runs_demog_and_listing():
    demog = [["", "", "", "Xanomeline", "Xanomeline"], ["", "", "Placebo", "Low", "High"]]
    runs = header_runs(demog, (True, True))
    assert runs[0] == [(0, 2), (2, 1), (3, 2)]
    listing = [
        ["Treatment", "Adverse Event", "Dates", "Dates", "", "", ""],
        ["Arm", "Term", "Start", "End", "Severity", "Serious", "Outcome"],
    ]
    runs = header_runs(listing, (True, True))
    assert runs[0] == [(0, 1), (1, 1), (2, 2), (4, 3)]
    assert runs[1] == [(i, 1) for i in range(7)]


def test_header_runs_never_cross_upper_boundary():
    texts = [["A", "A", "B"], ["x", "x", "x"]]
    assert header_runs(texts, (True, True))[1] == [(0, 2), (2, 1)]
    assert header_runs(texts, (False, True))[1] == [(0, 3)]
    assert header_runs(texts, (True, False))[1] == [(0, 1), (1, 1), (2, 1)]


# -- refine semantics ------------------------------------------------------------


def test_header_pad_refines(df):
    ct = c.clintable(df).clin_header_pad(above=3, rule_to_body=6).clin_header_pad(below=2)
    hp = ct.spec.header_pad
    assert hp.rule_to_body == 6
    assert [(op[1], op[2]) for op in hp.ops] == [(3, None), (None, 2)]


def test_row_height_refines_and_units(df):
    ct = c.clintable(df).clin_row_height(body=14, rule="exact")
    ct = ct.clin_row_height(title=1, unit="in", header_leading=0.8)
    p = ct.spec.pitch
    assert p.body == 14 and p.title == 72 and p.rule == "exact" and p.header_leading == 0.8
    ct = ct.clin_row_height(footnote=1)  # unit "in" kept
    assert ct.spec.pitch.footnote == 72
    assert ct.spec.pitch.header_leading == 0.8
    assert c.clintable(df).spec.pitch.effective_rule == "atleast"
    for bad in (0, -1, 11):
        with pytest.raises(ValueError):
            c.clintable(df).clin_row_height(header_leading=bad)
    with pytest.raises(ValueError):
        c.clintable(df).clin_row_height(rule="loose")


def test_spanner_rule_refines_rows(df):
    ct = c.clintable(df).clin_spanner_rule(rows=[1]).clin_spanner_rule(border=c.Rule(2))
    assert ct.spec.spanner_rule.rows == (1,)
    assert ct.spec.spanner_rule.border == c.Rule(2)
    with pytest.raises(TypeError):
        ct.clin_spanner_rule(border="yes")


def test_col_widths_merge(df):
    ct = c.clintable(df).clin_col_widths(x=0.2).clin_col_widths({"y": 0.3})
    assert dict(ct.spec.widths) == {"x": 0.2, "y": 0.3}


# -- titles and footnotes --------------------------------------------------------


def test_titles_lines_and_alignment(df):
    ct = c.clintable(df).clin_add_titles([("L", "R"), "Mid", ["One"]], align=[None, "left", None])
    lines = ct.spec.titles.lines
    assert [l.parts for l in lines] == [("L", "R"), ("Mid",), ("One",)]
    assert [l.effective_align for l in lines] == ["split", "left", None]
    with pytest.raises(ValueError):
        c.clintable(df).clin_add_titles([("a", "b", "c")])
    with pytest.raises(ValueError):
        c.clintable(df).clin_add_titles([("a", "b")], align="left")
    with pytest.raises(ValueError):
        c.clintable(df).clin_add_titles(["a"], align="split")
    with pytest.raises(ValueError):
        c.clintable(df).clin_add_titles(["a", "b"], align=["left", "left", "left"])


def test_tokens(df):
    ct = c.clintable(df).clin_add_footnotes(["File {FILE} {UNKNOWN} {PAGE}"], tokens={"FILE": "t.R"})
    block = ct.spec.footnotes
    assert block.render_line(block.lines[0]) == ("File t.R {UNKNOWN} {PAGE}",)
    with pytest.raises(ValueError):
        c.clintable(df).clin_add_titles(["x"], tokens={"PAGE": 1})


def test_ft_and_new_title_footnote(df):
    ft = c.new_title_footnote([("a", "b", "c"), "d"], "footnotes")
    ct = c.clintable(df).clin_add_footnotes(ft=ft)
    assert ct.spec.footnotes is ft
    with pytest.raises(ValueError):
        c.clintable(df).clin_add_footnotes(ft=ft, align="left")
    with pytest.raises(ValueError):
        c.clintable(df).clin_add_footnotes(["x"], ft=ft)
    with pytest.raises(ValueError):
        c.new_title_footnote([("a", "b", "c", "d")])
    with pytest.raises(ValueError):
        c.new_title_footnote(["a"], sect="body")


def test_ls_data_frame(df):
    spec = frame(
        {
            "type": ["Title", "footnotes", "title", "footnote_page"],
            "text1": ["T1", "F1", "T2", "P1"],
            "text2": ["", "F1r", None, ""],
            "align": ["left", "", None, "right"],
        }
    )
    ct = c.clintable(df).clin_add_titles(spec).clin_add_footnotes(spec).clin_add_footnote_page(spec)
    assert [(l.parts, l.align) for l in ct.spec.titles.lines] == [(("T1",), "left"), (("T2",), None)]
    assert [l.parts for l in ct.spec.footnotes.lines] == [("F1", "F1r")]
    assert ct.spec.footnote_page.lines[0].align == "right"
    with pytest.raises(ValueError):
        c.clintable(df).clin_add_titles(spec, align="left")
    only_titles = frame({"type": ["Title", "title"], "text1": ["T1", "T2"]})
    ct2 = c.clintable(df).clin_add_footnotes(["keep"]).clin_add_footnotes(only_titles)
    assert ct2.spec.footnotes.lines[0].parts == ("keep",)


def test_replace_pagenums(df):
    ct = c.clintable(df)
    assert c.clin_replace_pagenums(ct) is ct
    assert ct.clin_replace_pagenums() is ct
    with pytest.raises(TypeError):
        c.clin_replace_pagenums(df)


# -- documents ---------------------------------------------------------------------


def test_clindoc(df):
    a = c.clintable(df).clin_add_titles(["A"])
    b = c.clintable(df)
    one = c.clindoc(a)
    assert one.spec.titles is a.spec.titles
    with pytest.warns(UserWarning):
        two = c.clindoc(a, b)
    assert two.spec.titles is None
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        three = c.clindoc([b, b])
    assert len(three.tables) == 2
    three = three.clin_add_titles(["Doc"]).clin_add_footnote_page(["fn"])
    assert three.spec.titles.lines[0].parts == ("Doc",)
    assert len(three.pages()) == 2
    with pytest.raises(TypeError):
        c.clindoc(df)


def test_options_registry():
    assert c.options.get("docx") == c.PageSetup()
    a4 = c.PageSetup.a4()
    with c.options.using(docx=a4):
        assert c.clinify_docx_default() == a4
    assert c.clinify_docx_default() == c.PageSetup()
    c.options.set(preview_pages=5)
    assert c.options.get("preview_pages") == 5
    with pytest.raises(KeyError):
        c.options.get("nope")
    with pytest.raises(TypeError):
        c.options.set(docx="A4")


def test_registered_surface_function_runs_at_creation(df):
    seen = []

    def my_titles(x, **kw):
        seen.append(1)
        return x.clin_part_style(titles=c.Look(bold=True))

    with c.options.using(titles=my_titles):
        ct = c.clintable(df)
    assert seen == [1]
    assert ct.spec.part_styles["titles"].whole.bold is True


def test_repr(df):
    r = repr(c.clintable(df).clin_page_by(max_rows=2))
    assert "5 rows" in r and "4 displayed columns" in r and "3 planned pages" in r
