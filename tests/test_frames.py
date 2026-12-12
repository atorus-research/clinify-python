"""Data adapters and value-to-text conversion (spec 01 §2, 03 §3.2)."""

import datetime as dt
import math

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")

import clinify as c
from clinify.frames import adapt, value_text


@pytest.mark.parametrize(
    "value,text",
    [
        (" 7 (79.5%)", " 7 (79.5%)"),
        (None, ""),
        (float("nan"), ""),
        (pd.NA, ""),
        (pd.NaT, ""),
        (True, "TRUE"),
        (False, "FALSE"),
        (np.bool_(True), "TRUE"),
        (12, "12"),
        (np.int64(1234567), "1234567"),
        (21.0, "21"),
        (2.62, "2.62"),
        (np.float64(0.1 + 0.2), "0.3"),
        (float("inf"), "Inf"),
        (-math.inf, "-Inf"),
        (dt.date(2025, 4, 2), "2025-04-02"),
        (dt.datetime(2025, 4, 2, 13, 5), "2025-04-02 13:05:00"),
        (pd.Timestamp("2025-04-02 13:05:00"), "2025-04-02 13:05:00"),
        (np.datetime64("2025-04-02"), "2025-04-02"),
    ],
)
def test_value_text(value, text):
    assert c.frames.texts_of([value], [c.frames._is_missing_scalar(value)])[0] == text


def test_value_text_other():
    assert value_text(complex(1, 2)) == str(complex(1, 2))


def test_pandas_adapter_does_not_copy_or_mutate():
    df = pd.DataFrame({"a": [1.0, None, 3.5], "b": pd.Categorical(["x", "y", "x"]), "d": [True, False, None]})
    before = df.copy()
    ct = c.clintable(df)
    assert ct.data is df
    ad = ct.spec.data
    assert ad.text("a") == ["1", "", "3.5"]
    assert ad.text("b") == ["x", "y", "x"]
    assert ad.text("d") == ["TRUE", "FALSE", ""]
    assert ad.missing("a").tolist() == [False, True, False]
    pd.testing.assert_frame_equal(df, before)


def test_polars_adapter():
    pl = pytest.importorskip("polars")
    df = pl.DataFrame({"a": [1.0, None, float("nan")], "s": ["x", None, ""], "i": [1, 2, 3]})
    ad = adapt(df)
    assert ad.names == ("a", "s", "i")
    assert ad.missing("a").tolist() == [False, True, True]
    assert ad.text("a") == ["1", "", ""]
    assert ad.text("s") == ["x", "", ""]
    assert ad.text("i") == ["1", "2", "3"]
    lazy = adapt(df.lazy())
    assert lazy.n_rows == 3


def test_numpy_structured_array():
    arr = np.array([(1, 2.5, "a"), (2, np.nan, "b")], dtype=[("id", "i4"), ("v", "f8"), ("s", "U3")])
    ct = c.clintable(arr)
    assert ct.spec.data.names == ("id", "v", "s")
    assert ct.spec.data.text("v") == ["2.5", ""]
    assert ct.spec.data.text("s") == ["a", "b"]


def test_rejects_bad_input():
    with pytest.raises(TypeError):
        c.clintable([[1, 2]])
    with pytest.raises(TypeError):
        c.clintable(pd.DataFrame({0: [1]}))


def test_labels_from_attrs_and_argument():
    df = pd.DataFrame({"a": [1], "b": [2], "c": [3]})
    df.attrs["labels"] = {"a": "Alpha||Top", "b": "Beta"}
    ct = c.clintable(df, labels={"b": "Bee"})
    assert ct.spec.header.cells["a"] == ("Alpha", "Top")
    assert ct.spec.header.cells["b"] == ("Bee",)
    assert ct.spec.header.cells["c"] == ("c",)
    assert c.clintable(df, use_labels=False).spec.header.cells["a"] == ("a",)


def test_coerce_character_compares_text():
    df = pd.DataFrame({"p": [1, 1.0, 2], "v": [1, 2, 3]})
    assert len(c.clintable(df).clin_page_by("p").pages()) == 2
    ct = c.clintable(df, coerce_character=True).clin_page_by("p")
    assert ct.spec.data.text("p") == ["1", "1", "2"]
    assert len(ct.pages()) == 2
