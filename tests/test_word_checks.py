"""The Word check documents of examples/word_checks.py (09 §9.4, V2-V7) are written and well formed."""

from __future__ import annotations

import pathlib
import sys
import zipfile
import xml.etree.ElementTree as ET

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))

word_checks = pytest.importorskip("word_checks")
W = word_checks.W


def _doc(path):
    with zipfile.ZipFile(path) as z:
        return ET.fromstring(z.read("word/document.xml"))


@pytest.fixture(scope="module")
def written(tmp_path_factory):
    from conftest import SPEC_DIR

    out = tmp_path_factory.mktemp("word-checks")
    names = word_checks.write_all(SPEC_DIR, out)
    return out, names


def test_all_items_written_with_readme(written):
    out, names = written
    expected = {"v2_auto_page", "v3_header_leading", "v4_header_footer", "v5_rule_widths", "v7_bottom_edge",
                "r1_rule_a_bottom", "r1_rule_b_top", "r1_rule_c_both"}
    assert expected <= {n[:-5] for n in names}
    readme = (out / "README.md").read_text()
    for n in names:
        assert "`%s`" % n in readme
        root = _doc(out / n)
        body = list(root.find(W + "body"))
        assert body[-1].tag == W + "sectPr"  # one section, properties at the end of the body
        assert len(list(root.iter(W + "sectPr"))) == 1


def test_v6_padding_exactly_size(written):
    """V6 closed (Q23): the demog document asks Word for exactly 9 pt above padded rows."""
    out, names = written
    if "v6_demog.docx" not in names:
        pytest.skip("demog input not available")
    tbl = _doc(out / "v6_demog.docx").find(f"{W}body/{W}tbl")
    tops = set()
    for tr in tbl.findall(W + "tr"):
        m = tr.find(f"{W}tc/{W}tcPr/{W}tcMar/{W}top")
        if m is not None:
            tops.add(m.get(W + "w"))
    assert "180" in tops and "280" not in tops


def _line_words(spec):
    """Synthetic pdftotext words: [(text, x, top)] -> [text, x, top, x + 10, top + 8]."""
    return [[t, x, y, x + 10, y + 8] for t, x, y in spec]


def test_measure_v6():
    pitch = 10.45
    tops, y = [], 140.0
    for i in range(10):
        if i in (3, 6, 8):
            y += 9.0
        tops.append(y)
        y += pitch
    words = _line_words([("w%d" % i, 80, t) for i, t in enumerate(tops)])
    rules = [[70, 70, 770, 71, "#666666"], [70, 131, 770, 132, "#666666"], [70, 549, 770, 550, "#000000"]]
    errors, notes = word_checks.measure_v6({"pages": [{"words": words, "rules": rules}]})
    assert errors == [] and sum("padded row" in n for n in notes) == 3
    words[6][2] += 1.0  # 10 pt instead of 9
    errors, _ = word_checks.measure_v6({"pages": [{"words": words, "rules": rules}]})
    assert len(errors) == 1 and "differs by 1.00" in errors[0]


def test_v7_markup(written):
    """V7: under_titles on the last title row and end_of_body on the last body row, bottom only."""
    out, _ = written
    path = out / "v7_bottom_edge.docx"
    root = _doc(path)
    tables = root.find(W + "body").findall(W + "tbl")
    assert len(tables) == 2
    for tbl in tables:
        trs = tbl.findall(W + "tr")
        last = trs[-1]
        sides = {tuple(sorted(x.tag[len(W):] for x in tc.find(f"{W}tcPr/{W}tcBorders")))
                 for tc in last.findall(W + "tc")}
        assert sides == {("bottom",)}
        b = last.find(f"{W}tc/{W}tcPr/{W}tcBorders/{W}bottom")
        assert (b.get(W + "val"), b.get(W + "sz"), b.get(W + "color")) == ("single", "8", "000000")
    heights = [tr.find(f"{W}trPr/{W}trHeight") for tr in tables[1].findall(W + "tr")]
    assert heights[-1].get(W + "val") == "280" and heights[-1].get(W + "hRule") == "exact"
    with zipfile.ZipFile(path) as z:
        hdr = ET.fromstring(z.read("word/header1.xml"))
    trs = hdr.find(W + "tbl").findall(W + "tr")
    assert len(trs) == 3
    assert trs[-1].find(f".//{W}tcBorders/{W}bottom") is not None
    assert all(tr.find(f".//{W}tcBorders") is None for tr in trs[:-1])


def _v7_page(t, body_pitch, title_rule_off=0.0, body_rule_off=0.0):
    """Synthetic V7 page: rules where Word draws them (plus the given offsets).

    The title rule and table 1's rule are at the bottom of the last row; table 2 (exact rows) has
    its rule 1 pt (its thickness) above the row boundary, as Word draws it (Q-11).
    """
    titles = [36.0, 46.25, 56.5]
    head_bottom = 101.0  # bottom of the under-header rule: the first body row starts here
    if t == 1:  # auto rows: the text at the row top, the first row 6 pt lower (rule_to_body)
        body = [head_bottom + 6] + [head_bottom + 6 + body_pitch * i for i in range(1, 5)]
        end = body[-1] + body_pitch
    else:  # exact rows: the text 1 pt below each row top; rule one thickness above the boundary
        body = [head_bottom + 1 + body_pitch * i for i in range(5)]
        end = head_bottom + 5 * word_checks.V7_EXACT - 1.0
    words = _line_words([("V7-title-%d" % (i + 1), 80, y) for i, y in enumerate(titles)]
                        + [(word_checks.v7_token(t, r + 1), 80, y) for r, y in enumerate(body)])
    rules = [[70, titles[-1] + 10.25 + title_rule_off, 770, titles[-1] + 11.25 + title_rule_off, "#000000"],
             [70, 72, 770, 73, "#666666"],
             [70, head_bottom - 1, 770, head_bottom, "#666666"],
             [70, end + body_rule_off, 770, end + 1 + body_rule_off, "#000000"],
             [70, 549, 770, 550, "#000000"]]
    return {"words": words, "rules": rules}


def test_measure_v7():
    pages = [_v7_page(1, 10.45), _v7_page(2, 14.0)]
    errors, notes = word_checks.measure_v7({"pages": pages})
    assert errors == [], errors
    assert sum("under_titles" in n for n in notes) == 2 and sum("end_of_body" in n for n in notes) == 3
    # each line says which expectation applied (Q-11)
    assert any("table 1, auto" in n and "row boundary (auto rows)" in n for n in notes)
    assert any("from the layout" in n and "exact rows, Q-11" in n for n in notes)
    assert all("Q-11" not in n for n in notes if "under_titles" in n)
    # a rule drawn 1 pt higher than the bottom of the last row (auto rows) is reported with its offset
    pages = [_v7_page(1, 10.45, body_rule_off=-1.0), _v7_page(2, 14.0, title_rule_off=-0.75)]
    errors, _ = word_checks.measure_v7({"pages": pages})
    assert len(errors) == 2
    assert "end_of_body (table 1" in errors[0] and "differs by -1.00" in errors[0]
    assert "page 2 under_titles" in errors[1] and "differs by -0.75" in errors[1]
    # table 2 is judged from the layout (under-header rule + 5 x 14 pt - thickness), not from its text
    errors, notes = word_checks.measure_v7({"pages": [_v7_page(1, 10.45), _v7_page(2, 14.0, body_rule_off=-1.0)]})
    assert len(errors) == 1 and "table 2, from the layout" in errors[0] and "differs by -1.00" in errors[0]
    assert any("from the text" in n for n in notes)
    # an exact-height rule on the row boundary (compensated) no longer matches Word's behaviour
    errors, _ = word_checks.measure_v7({"pages": [_v7_page(1, 10.45), _v7_page(2, 14.0, body_rule_off=1.0)]})
    assert len(errors) == 1 and "table 2, from the layout" in errors[0] and "differs by 1.00" in errors[0]
    # an exact-height table whose rows Word did not make 14 pt
    errors, _ = word_checks.measure_v7({"pages": [_v7_page(1, 10.45), _v7_page(2, 12.0)]})
    assert any("expected 14.00 (exact)" in e for e in errors)
    errors, _ = word_checks.measure_v7({"pages": [_v7_page(1, 10.45)]})
    assert errors == ["table 2 not found"]


def test_measure_v7_word_run4():
    """The values recorded in word-check/2026-12-13-run4/v7_bottom_edge.txt (Word, Mac) pass (Q-11)."""
    titles = [("V7-title-%d" % (i + 1), 80, 56.28 - 10.12 * (2 - i)) for i in range(3)]
    title_rule = [70, 66.53, 770, 67.53, "#000000"]
    t1 = [143.80 - 10.50 * (4 - r) for r in range(1, 5)]
    page1 = {"words": _line_words(titles + [(word_checks.v7_token(1, r + 1), 80, y)
                                            for r, y in enumerate([t1[0] - 16.5] + t1)]),
             "rules": [title_rule, [70, 72, 770, 73, "#666666"],
                       [70, 154.33, 770, 155.33, "#000000"], [70, 549, 770, 550, "#000000"]]}
    t2 = [159.08 - 14.0 * (4 - r) for r in range(5)]
    page2 = {"words": _line_words(titles + [(word_checks.v7_token(2, r + 1), 80, y) for r, y in enumerate(t2)]),
             "rules": [title_rule, [70, 72, 770, 73, "#666666"], [70, 101.80, 770, 102.30, "#666666"],
                       [70, 171.33, 770, 172.33, "#000000"], [70, 549, 770, 550, "#000000"]]}
    errors, notes = word_checks.measure_v7({"pages": [page1, page2]})
    assert errors == [], errors
    layout = [n for n in notes if "from the layout" in n]
    assert len(layout) == 1 and "rule top 171.33, expected 171.30" in layout[0] and "Q-11" in layout[0]
    assert any("table 1, auto" in n and "rule top 154.33" in n and "expected 154.30" in n for n in notes)
    assert sum("under_titles" in n and "expected 66.40" in n for n in notes) == 2
    # without Q-11 (rule expected on the boundary 172.30) the same value is 0.97 pt off
    assert abs(171.33 - 172.30) > word_checks.TOL


def _between_row_borders(root):
    """(row index, side) of every border on a row boundary inside the first table, after the first row."""
    tbl = root.find(f"{W}body/{W}tbl")
    found = set()
    for i, tr in enumerate(tbl.findall(W + "tr")):
        for tc in tr.findall(W + "tc"):
            b = tc.find(f"{W}tcPr/{W}tcBorders")
            if b is not None:
                for side in b:
                    found.add((i, side.tag[len(W):]))
    return found


def test_r1_variants(written):
    """A and B are rewritten from the writer's output; C (both sides, Q-9) is the writer's output."""
    out, _ = written
    a = _between_row_borders(_doc(out / "r1_rule_a_bottom.docx"))
    b = _between_row_borders(_doc(out / "r1_rule_b_top.docx"))
    c = _between_row_borders(_doc(out / "r1_rule_c_both.docx"))
    assert a == {(0, "bottom"), (1, "bottom"), (2, "bottom")}
    assert b == {(1, "top"), (2, "top"), (3, "top")}
    assert c == a | b
    # the spanner rule stays over the spanned columns only
    tbl = _doc(out / "r1_rule_b_top.docx").find(f"{W}body/{W}tbl")
    row = tbl.findall(W + "tr")[2]
    tops = [tc.find(f"{W}tcPr/{W}tcBorders/{W}top") is not None for tc in row.findall(W + "tc")]
    assert tops == [True, True, True, True, False]


def test_v2_groups():
    groups = word_checks.v2_groups()
    assert len(groups) == 31
    assert dict(groups)[word_checks.V2_LONG] == 80
    assert all(3 <= n <= 8 for g, n in groups if g != word_checks.V2_LONG)


def test_rule_sides_round_trip(written):
    out, _ = written
    with zipfile.ZipFile(out / "r1_rule_c_both.docx") as z:
        c = z.read("word/document.xml")
    a = word_checks.rule_sides(c, "bottom")
    assert _between_row_borders(ET.fromstring(word_checks.rule_sides(a, "both"))) == \
        _between_row_borders(ET.fromstring(c))
    assert _between_row_borders(ET.fromstring(word_checks.rule_sides(a, "top"))) == \
        _between_row_borders(ET.fromstring(word_checks.rule_sides(c, "top")))
    with pytest.raises(ValueError):
        word_checks.rule_sides(c, "left")
