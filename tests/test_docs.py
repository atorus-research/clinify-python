"""The documentation site: every public name has an API entry and a docstring; the gallery runs."""

from __future__ import annotations

import inspect
import os
import re
import runpy
from pathlib import Path

import pytest

import clinify

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "docs" / "api"
GALLERY = ROOT / "docs" / "gallery"

# names documented under another path
_DOCUMENTED_AS = {"options": "clinify.defaults.Options"}


def _api_targets() -> set[str]:
    out = set()
    for md in API.glob("*.md"):
        out.update(re.findall(r"^::: ([\w.]+)\s*$", md.read_text(encoding="utf-8"), flags=re.M))
    return out


def test_every_public_name_in_api_reference():
    targets = _api_targets()
    missing = [n for n in clinify.__all__ if _DOCUMENTED_AS.get(n, "clinify." + n) not in targets]
    assert not missing, "not in docs/api/*.md: %s" % missing


def test_api_reference_names_exist():
    for t in _api_targets():
        mod, _, name = t.rpartition(".")
        assert hasattr(__import__(mod, fromlist=[name]), name), t


@pytest.mark.parametrize("name", [n for n in clinify.__all__ if n != "UNSET"])
def test_public_docstrings(name):
    obj = getattr(clinify, name)
    if name == "options":
        obj = type(obj)
    doc = inspect.getdoc(obj) or ""
    assert len(doc) >= 40, name
    if inspect.isfunction(obj) and len(inspect.signature(obj).parameters) > 1:
        assert "Args:" in doc, name


@pytest.mark.parametrize("script", sorted(p.name for p in GALLERY.glob("*.py")))
def test_gallery_example_runs(script, tmp_path):
    pytest.importorskip("pandas")
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        runpy.run_path(str(GALLERY / script), run_name="__main__")
    finally:
        os.chdir(cwd)
    out = tmp_path / script.replace(".py", ".docx")
    assert out.exists() and out.stat().st_size > 1000
