"""The Word check documents of examples/word_checks.py (09 §9.4, V2-V6) are written and well formed."""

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
    expected = {"v2_auto_page", "v3_header_leading", "v4_header_footer", "v5_rule_widths",
                "r1_rule_a_bottom", "r1_rule_b_top", "r1_rule_c_both"}
    assert expected <= {n[:-5] for n in names}
    readme = (out / "README.md").read_text()
    for n in names:
        assert "`%s`" % n in readme
        root = _doc(out / n)
        body = list(root.find(W + "body"))
        assert body[-1].tag == W + "sectPr"  # one section, properties at the end of the body
        assert len(list(root.iter(W + "sectPr"))) == 1


def test_v6_constant_restored(written):
    from clinify import defaults as D

    assert D.GROUP_PAD_BASE == 5.0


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
