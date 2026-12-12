"""Pagination parity with R clinify's page splits (spec 09 §9.2, 04)."""

"""Every test runs with numpy's vectorised branch and with plain Python (``vec_mode``)."""

import importlib.util
import json

import pytest

import clinify as c
from conftest import INPUTS

pytestmark = pytest.mark.usefixtures("vec_mode")
HAVE_PANDAS = importlib.util.find_spec("pandas") is not None


def _read(path):
    """pandas when installed; otherwise polars (the job without numpy)."""
    if HAVE_PANDAS:
        import pandas as pd

        return pd.read_csv(path, keep_default_na=False)
    import polars as pl

    return pl.read_csv(path)

ALT = [["disp", "drat", "wt"], ["qsec", "vs", "am"], ["gear", "carb"]]
KEY = ["mpg", "cyl", "hp"]

SCENARIOS = {
    "page_by": lambda x: c.clin_page_by(x, "page"),
    "page_group": lambda x: x.clin_page_by("page").clin_group_by("groups", when="change"),
    "group_only": lambda x: c.clin_group_by(x, "groups", when="change"),
    "group_caption_change": lambda x: c.clin_group_by(x, "groups", caption_by="captions"),
    "multi_group_notempty": lambda x: x.clin_page_by("page").clin_group_by(["groups", "captions"], when="notempty"),
    "group_caption_notempty": lambda x: c.clin_group_by(x, "groups", caption_by="captions", when="notempty"),
    "max_rows": lambda x: c.clin_page_by(x, max_rows=7),
    "max_rows_group": lambda x: x.clin_page_by(max_rows=7).clin_group_by("groups2"),
    "max_rows_group_caption_alt": lambda x: x.clin_page_by(max_rows=36)
    .clin_group_by("groups", caption_by="captions")
    .clin_alt_pages(KEY, ALT),
    "alt_only": lambda x: c.clin_alt_pages(x, KEY, ALT),
    "page_alt": lambda x: x.clin_page_by("page").clin_alt_pages(KEY, ALT),
    "r1_max": lambda x: x.clin_page_by(max_rows=5).clin_group_by("g"),
    "r2_max": lambda x: x.clin_page_by(max_rows=4).clin_group_by("g", caption_by="c"),
    "r3_max": lambda x: x.clin_page_by(max_rows=6).clin_group_by(["g", "h"]),
    "r2_groups": lambda x: c.clin_group_by(x, "g", caption_by="c"),
}


@pytest.fixture(scope="module")
def fixtures(inputs_dir):
    d = inputs_dir / "pagination-fixtures"
    scen = json.loads((d / "r_pagination.json").read_text())
    data = {}
    for name in ("refdat3", "padded", "r1", "r2", "r3"):
        data[name] = _read(d / f"{name}.csv")
    return {s["name"][0]: s for s in scen}, data


def _as_lists(pages):
    return [
        {
            "rows": [int(i) for i in p.rows],
            "cols": list(p.columns),
            "label": None if p.label is None else list(p.label),
            "captions": None if p.caption is None else [p.caption],
        }
        for p in pages
    ]


def test_every_scenario_is_covered(fixtures):
    scen, _ = fixtures
    assert set(scen) == set(SCENARIOS)
    assert sum("error" not in s for s in scen.values()) == 13


@pytest.mark.parametrize("name", [n for n in SCENARIOS if n not in ("r2_max", "r3_max")])
def test_matches_r(fixtures, name):
    scen, data = fixtures
    s = scen[name]
    ct = SCENARIOS[name](c.clintable(data[s["data"][0]]))
    got = _as_lists(ct.pages())
    exp = s["pages"]
    assert len(got) == len(exp)
    for g, e in zip(got, exp):
        assert g == e


@pytest.mark.parametrize("name,n_pages", [("r2_max", 250), ("r3_max", 41)])
def test_r_error_scenarios_page_one_row_each(fixtures, name, n_pages):
    """Q1: R's error is a defect; every row is a new group, so a new page (04 §4.6)."""
    scen, data = fixtures
    assert "error" in scen[name]
    df = data[scen[name]["data"][0]]
    ct = SCENARIOS[name](c.clintable(df))
    pages = ct.pages()
    assert len(pages) == n_pages
    for i, p in enumerate(pages):
        assert list(p.rows) == [i]
        if name == "r2_max":
            assert p.label == (df["g"][i],)
            assert p.caption == df["c"][i]
        else:
            assert p.label == (df["g"][i], df["h"][i])
            assert p.caption is None


def test_r2_max_equals_r2_groups_fixture(fixtures):
    scen, data = fixtures
    ct = SCENARIOS["r2_max"](c.clintable(data["r2"]))
    assert _as_lists(ct.pages()) == scen["r2_groups"]["pages"]


def test_polars_gives_same_plan(fixtures):
    pl = pytest.importorskip("polars")
    scen, _ = fixtures
    d = INPUTS / "pagination-fixtures"
    for name in ("page_group", "multi_group_notempty", "group_caption_notempty", "max_rows_group_caption_alt", "r1_max"):
        s = scen[name]
        df = pl.read_csv(d / f"{s['data'][0]}.csv")
        got = _as_lists(SCENARIOS[name](c.clintable(df)).pages())
        assert got == s["pages"], name
