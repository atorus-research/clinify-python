"""numpy is optional (answer to Q-4).

Without numpy the library runs in plain Python and writes the same documents: every part is
byte-identical except ``docProps/core.xml``, which carries the time of writing.

- ``test_same_documents_both_branches`` switches numpy's vectorised branch off in-process.
- ``test_numpy_hidden_from_import`` writes the three cases in a fresh interpreter in which
  ``import numpy`` fails, and compares them with documents written here with numpy.
- ``test_cases_without_numpy`` runs in any environment, including the CI job that has no numpy
  installed (it reads the cases with polars there).
"""

import importlib.util
import os
import pathlib
import subprocess
import sys
import textwrap

import pytest

import clinify as c
from clinify import _vec
from cases import BUILDERS, CASE_PAGE, write_case
from docx_util import parts, write

ROOT = pathlib.Path(__file__).resolve().parents[1]
HAVE_NUMPY = importlib.util.find_spec("numpy") is not None
HAVE_POLARS = importlib.util.find_spec("polars") is not None
EXPECTED_PAGES = {"demog": 1, "alt": 11, "listing": 40}  # alt: 10 table pages + footnote page


def _without_core(data):
    p = parts(data)
    p.pop("docProps/core.xml")
    return p


def _engines():
    out = []
    if importlib.util.find_spec("pandas"):
        out.append("pandas")
    if HAVE_POLARS:
        out.append("polars")
    return out


@pytest.mark.skipif(not HAVE_NUMPY, reason="needs numpy to compare the two branches")
@pytest.mark.parametrize("engine", _engines())
def test_same_documents_both_branches(inputs_dir, engine):
    for name, build in BUILDERS.items():
        before = _vec.use_numpy(True)
        try:
            with_np = write(build(inputs_dir, engine), CASE_PAGE)
            html_np = build(inputs_dir, engine).to_html()
            _vec.use_numpy(False)
            plain_table = build(inputs_dir, engine)
            plain = write(plain_table, CASE_PAGE)
            html_plain = plain_table.to_html()
            assert all(isinstance(p.rows, range) for p in plain_table.pages())
        finally:
            _vec.use_numpy(before)
        assert _without_core(with_np) == _without_core(plain), name
        assert html_np == html_plain, name


_CHILD = textwrap.dedent(
    """
    import sys
    sys.modules["numpy"] = None  # any "import numpy" now raises ImportError
    out = sys.argv[1]
    import clinify
    from clinify import _vec
    from cases import BUILDERS, write_case
    import pathlib
    assert not _vec.numpy_enabled()
    for name, build in BUILDERS.items():
        x = build(pathlib.Path(sys.argv[2]), "polars")
        write_case(x, pathlib.Path(out) / (name + ".docx"))
        x.to_html()
    assert clinify.make_grouped_pagenums(["a", "a", "b"], 1) == [1, 2, 3]
    loaded = [m for m, v in sys.modules.items() if m.split(".")[0] == "numpy" and v is not None]
    assert not loaded, loaded
    print("ok")
    """
)


@pytest.mark.skipif(not (HAVE_NUMPY and HAVE_POLARS), reason="needs numpy and polars")
def test_numpy_hidden_from_import(inputs_dir, tmp_path):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT / "src"), str(ROOT / "tests")])}
    env.pop("CLINIFY_NO_NUMPY", None)
    run = subprocess.run(
        [sys.executable, "-c", _CHILD, str(tmp_path), str(inputs_dir)],
        capture_output=True, text=True, env=env, cwd=str(tmp_path), timeout=300,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip() == "ok"
    before = _vec.use_numpy(True)
    try:
        for name, build in BUILDERS.items():
            ref = write(build(inputs_dir, "polars"), CASE_PAGE)
            got = (tmp_path / (name + ".docx")).read_bytes()
            assert _without_core(ref) == _without_core(got), name
    finally:
        _vec.use_numpy(before)


@pytest.mark.parametrize("name", list(BUILDERS))
def test_cases_without_numpy(inputs_dir, tmp_path, name):
    before = _vec.use_numpy(False)
    try:
        x = BUILDERS[name](inputs_dir)
        pages = x.pages()
        assert all(isinstance(p.rows, range) for p in pages)
        path = tmp_path / (name + ".docx")
        write_case(x, path)
        doc = parts(path.read_bytes())["word/document.xml"].decode("utf-8")
        assert len(pages) + (1 if name == "alt" else 0) == EXPECTED_PAGES[name]
        assert doc.count("<w:tbl>") >= len(pages)
    finally:
        _vec.use_numpy(before)


def test_vec_helpers_agree():
    """Both branches of each helper give the same values on awkward inputs."""
    raw = ["a", "a", None, "", "b", "b", 1, 1.0, (1, 2), (1, 2)]
    miss = [v is None for v in raw]

    def run():
        return (
            _vec.to_list(_vec.changed(raw, miss)),
            _vec.to_list(_vec.notempty(raw, miss)),
            _vec.to_list(_vec.with_first(_vec.falses(4))),
            _vec.true_positions(_vec.either([True, False, False], [False, False, True])),
            _vec.to_list(_vec.last_true_index([False, True, False, False, True])),
            list(_vec.index_run(3, 6)),
        )

    plain_before = _vec.use_numpy(False)
    try:
        plain = run()
        if HAVE_NUMPY:
            _vec.use_numpy(True)
            assert run() == plain
    finally:
        _vec.use_numpy(plain_before)
    assert plain[0] == [False, False, False, False, True, False, True, False, True, False]
    assert plain[1] == [True, True, False, False, True, True, True, True, True, True]
    assert plain[4] == [-1, 1, 1, 1, 4]


def test_type_helpers():
    assert _vec.is_integer(3) and not _vec.is_integer(True) and not _vec.is_integer(2.0)
    assert _vec.is_bool(False) and not _vec.is_bool(0)
    if HAVE_NUMPY:
        import numpy as np

        assert _vec.is_integer(np.int32(3)) and not _vec.is_integer(np.bool_(True))
        assert _vec.is_bool(np.bool_(True)) and _vec.is_array(np.zeros(2))
    assert c.make_grouped_pagenums(["x", "x", "y"], 1) == [1, 2, 3]
