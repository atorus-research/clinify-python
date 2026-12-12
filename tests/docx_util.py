"""Helpers for reading written documents in tests."""

import io
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def write(x, setup=None, **kw):
    import clinify

    buf = io.BytesIO()
    if setup is not None:
        with clinify.options.using(docx=setup):
            clinify.write_clindoc(x, buf, **kw)
    else:
        clinify.write_clindoc(x, buf, **kw)
    return buf.getvalue()


def parts(data):
    zf = zipfile.ZipFile(io.BytesIO(data))
    return {n: zf.read(n) for n in zf.namelist()}


def xml(data, name="word/document.xml"):
    return ET.fromstring(parts(data)[name])


def a(el, name):
    return el.get(W + name)


def body_tables(root):
    return root.find(W + "body").findall(W + "tbl")


def text_of(el):
    return "".join(t.text or "" for t in el.iter(W + "t"))


def rows(tbl):
    return tbl.findall(W + "tr")


def cells(tr):
    return tr.findall(W + "tc")


def frame(columns):
    """A data frame from a dict of lists: pandas when installed, else polars (no-numpy job)."""
    import importlib.util

    if importlib.util.find_spec("pandas"):
        import pandas as pd

        return pd.DataFrame(columns)
    import polars as pl

    return pl.DataFrame(columns)
