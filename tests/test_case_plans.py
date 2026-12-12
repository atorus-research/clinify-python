"""Page plans of the three cases (spec 09 §9.2, 04 §4.9)."""

"""Each test runs twice: with numpy's vectorised branch and with plain Python (fixture
``vec_mode``, answer to Q-4)."""

import pytest

from cases import build_alt, build_demog, build_listing, read_case

pytestmark = pytest.mark.usefixtures("vec_mode")


def test_demog_plan(inputs_dir):
    ct = build_demog(inputs_dir)
    pages = ct.pages()
    assert len(pages) == 1
    assert list(pages[0].rows) == list(range(17))
    assert pages[0].columns == ("row_label1", "row_label2", "pbo", "low", "high")


def test_alt_plan(inputs_dir):
    ct = build_alt(inputs_dir)
    pages = ct.pages()
    assert len(pages) == 10
    rows = [(int(p.rows[0]), int(p.rows[-1])) for p in pages[::2]]
    assert rows == [(0, 11), (12, 14), (15, 26), (27, 38), (39, 39)]
    for p in pages[::2]:
        assert p.columns == ("id", "name", "a", "b", "c")
    for p in pages[1::2]:
        assert p.columns == ("id", "name", "d", "e")
    assert [p.label for p in pages] == [("Group A",)] * 4 + [("Group B",)] * 6
    assert [p.caption for p in pages] == ["Caption one"] * 4 + ["Caption two"] * 6


def test_listing_plan(inputs_dir):
    ct = build_listing(inputs_dir)
    pages = ct.pages()
    assert len(pages) == 40
    dat = read_case(inputs_dir, "listing")
    subjects = list(dict.fromkeys(dat["USUBJID"].to_list()))
    assert len(subjects) == 20
    for k, p in enumerate(pages):
        assert len(p.rows) == (20 if k % 2 == 0 else 5)
        assert p.label == (subjects[k // 2],)
        assert p.caption is None
        assert p.columns == ("ARM", "AETERM", "AESTDTC", "AEENDTC", "AESEV", "AESER", "AEOUT")
