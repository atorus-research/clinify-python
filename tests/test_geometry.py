"""Reference geometry fixtures and the comparison tool (spec 09 §9.3, examples/geometry.py)."""

import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys

import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "examples"))
import geometry as G  # noqa: E402

PAGES = {"demog": 1, "alt": 11, "listing": 40}
CAN_EXTRACT = shutil.which("pdftotext") is not None and importlib.util.find_spec("pypdf") is not None


@pytest.fixture(scope="module", params=list(PAGES))
def case(request):
    return request.param, G.load_fixture(request.param)


def test_fixture_contents(case):
    name, ref = case
    assert ref["format"] == G.FORMAT_VERSION
    assert ref["source"] == "inputs/cases/%s/r-clinify-word.pdf" % name
    assert len(ref["pages"]) == PAGES[name]
    for page in ref["pages"]:
        assert (page["width"], page["height"]) == (842.0, 595.25)  # A4 landscape (05 §5.3.2)
        assert page["words"] and page["rules"]
        assert page["text_fonts"] == [["CourierNewPSMT", 9.0]]
        for r in page["rules"]:
            assert 0 < r[3] - r[1] <= G.RULE_MAX_HEIGHT
    json.dumps(ref)


def test_fixture_matches_reference_pdf(case, inputs_dir):
    name, ref = case
    pdf = inputs_dir / "cases" / name / "r-clinify-word.pdf"
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == ref["sha256"]


@pytest.mark.skipif(not CAN_EXTRACT, reason="needs poppler's pdftotext and pypdf")
def test_extraction_reproduces_fixture(case, inputs_dir):
    name, ref = case
    got = G.extract(inputs_dir / "cases" / name / "r-clinify-word.pdf")
    # other poppler or pypdf versions may round differently; the fixture must still compare equal
    assert G.compare(ref, got, tol=0.05) == []


def test_self_comparison_passes(case):
    _, ref = case
    assert G.compare(ref, ref) == []


def _first_page(name="demog"):
    ref = G.load_fixture(name)
    return ref, copy.deepcopy(ref)


def test_word_tolerance():
    ref, got = _first_page()
    got["pages"][0]["words"][0][1] += 0.45
    got["pages"][0]["words"][0][2] -= 0.45
    assert G.compare(ref, got) == []
    got["pages"][0]["words"][0][1] += 0.1
    errs = G.compare(ref, got)
    assert len(errs) == 1 and "'Protocol:'" in errs[0] and "off by" in errs[0]


def test_word_multiset_and_lines():
    ref, got = _first_page()
    got["pages"][0]["words"][0][0] = "Protocol"
    errs = G.compare(ref, got)
    assert any("words missing: 'Protocol:'" in e for e in errs)
    assert any("not in the reference: 'Protocol'" in e for e in errs)
    ref, got = _first_page()
    w = got["pages"][0]["words"][0]
    w[2] += 10.25  # moved onto the next line
    errs = G.compare(ref, got, tol=20)
    assert any("on line 2, reference line 1" in e for e in errs)


def test_positions_compared_when_words_differ():
    """A page whose words differ (e.g. a wrong "Page x of N") still has its shared words' positions
    compared; the differing words are reported on their own (word-check/README.md, run 1 correction)."""
    ref, got = _first_page()
    words = got["pages"][0]["words"]
    page_no = next(i for i, w in enumerate(words) if w[0] == "of") + 1  # "Page 1 of 1": the total
    words[page_no][0] = "2"
    moved = next(w for w in words if w[0] == "Sex")
    moved[2] -= 2.0
    errs = G.compare(ref, got)
    assert any(e.startswith("page 1: words missing: ") for e in errs)
    assert any(e.startswith("page 1: words not in the reference: '2'") for e in errs)
    off = [e for e in errs if "off by" in e]
    assert len(off) == 1 and "'Sex'" in off[0] and "(+0.00, -2.00)" in off[0]
    assert not any("on line" in e for e in errs)


def test_nearest_pairs_for_repeated_text():
    """A text that occurs once more on one page: the extra occurrence is the unpaired one."""
    ref, got = _first_page()
    words = got["pages"][0]["words"]
    n = next(w for w in words if w[0] == "n")
    words.append(["n", n[1] + 300, n[2] + 50, n[3] + 300, n[4] + 50])
    errs = G.compare(ref, got)
    assert errs == ["page 1: words not in the reference: 'n'"]
    del words[-1]
    first = next(i for i, w in enumerate(words) if w[0] == "n")
    words[first][1] += 1.0  # one shared "n" moved, another removed
    removed = [i for i, w in enumerate(words) if w[0] == "n"][-1]
    del words[removed]
    errs = G.compare(ref, got)
    assert errs[0] == "page 1: words missing: 'n'"
    assert len(errs) == 2 and "'n'" in errs[1] and "off by (+1.00, +0.00)" in errs[1]


def test_rules():
    ref, got = _first_page()
    rules = got["pages"][0]["rules"]
    top = rules[0][1]
    first = [r for r in rules if r[1] == top]  # every segment of the first rule
    assert len(first) > 1
    for r in first:
        r[1] += 0.4
        r[3] += 0.4
    assert G.compare(ref, got) == []
    for r in first:
        r[1] += 0.2
        r[3] += 0.2
    errs = G.compare(ref, got)
    assert any("not found" in e for e in errs) and any("not in the reference" in e for e in errs)
    ref, got = _first_page()
    for r in got["pages"][0]["rules"]:
        if r[4] == "#666666":
            r[4] = "#000000"
    assert any("#666666" in e and "not found" in e for e in G.compare(ref, got))
    ref, got = _first_page()
    got["pages"][0]["rules"] = [r for r in got["pages"][0]["rules"] if r[4] == "#ffffff"]
    assert len([e for e in G.compare(ref, got) if "not found" in e]) == 4


def test_fonts_and_pages():
    ref, got = _first_page()
    got["pages"][0]["text_fonts"] = [["LiberationMono", 9.0]]
    assert G.compare(ref, got) == ["page 1: visible text in font LiberationMono (expected Courier New)"]
    got["pages"][0]["text_fonts"] = [["CourierNewPSMT", 10.0]]
    assert G.compare(ref, got) == ["page 1: text sizes [10.0], reference [9.0]"]
    alt = G.load_fixture("alt")
    short = copy.deepcopy(alt)
    short["pages"].pop()
    assert G.compare(alt, short) == ["page count: reference 11, got 10"]


def test_merge_rules():
    segs = [[10, 5, 50, 6, "#000000"], [50, 5, 51, 6, "#000000"], [51, 5, 90, 6, "#000000"],
            [95, 5, 99, 6, "#000000"], [10, 5, 90, 6, "#666666"], [10, 9, 90, 10, "#000000"]]
    assert G.merge_rules(segs) == [
        [10, 5, 90, 6, "#000000"], [10, 5, 90, 6, "#666666"], [95, 5, 99, 6, "#000000"], [10, 9, 90, 10, "#000000"],
    ]


@pytest.mark.skipif(not CAN_EXTRACT, reason="needs poppler's pdftotext and pypdf")
def test_command_line(inputs_dir):
    pdf = inputs_dir / "cases" / "demog" / "r-clinify-word.pdf"
    ok = subprocess.run([sys.executable, "-m", "examples.geometry", "compare", "demog", str(pdf)],
                        cwd=str(ROOT), capture_output=True, text=True)
    assert ok.returncode == 0 and ok.stdout.startswith("demog: PASS"), ok.stdout + ok.stderr
    bad = subprocess.run([sys.executable, str(ROOT / "examples" / "geometry.py"), "compare", "listing", str(pdf), "--json"],
                         capture_output=True, text=True)
    assert bad.returncode == 1
    assert json.loads(bad.stdout)["differences"][0] == "page count: reference 40, got 1"
