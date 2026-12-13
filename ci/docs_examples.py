"""MkDocs hook: run the gallery examples and show their output on the "Rendered examples" page.

Each script in ``docs/gallery/`` is run in a temporary folder during ``mkdocs build`` (or
``mkdocs serve``) and writes one ``.docx`` file. The documents are added to the site. When
LibreOffice (``soffice``) and poppler's ``pdftoppm`` are on the PATH, each document is also
converted to PDF and its first page(s) to PNG previews; otherwise the page links to the
``.docx`` files only. Set ``CLINIFY_DOCS_PREVIEWS=0`` to skip the previews.

A script that fails stops the build: the examples are part of the documentation.
"""

from __future__ import annotations

import html
import logging
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from mkdocs.structure.files import File

log = logging.getLogger("mkdocs.hooks.clinify_examples")

GALLERY = "gallery"          # folder under docs/ holding the example scripts
OUT = "gallery/out"          # where the generated files are served
PAGE = "rendered-examples.md"
MARKER = "<!-- rendered-examples -->"
# Order on the page: script name, heading, pages to preview. Scripts not listed follow, in name order.
EXAMPLES = [
    ("demographics", "A demographics summary", 1),
    ("ae_listing", "An adverse event listing", 2),
    ("alt_pages", "Column sets across pages", 3),
]
PREVIEW_PAGES = {name: n for name, _, n in EXAMPLES}
TITLES = {name: title for name, title, _ in EXAMPLES}

_state: dict = {}


def _scripts(docs_dir: Path) -> list[Path]:
    order = {name: i for i, (name, _, _) in enumerate(EXAMPLES)}
    return sorted((docs_dir / GALLERY).glob("*.py"), key=lambda p: (order.get(p.stem, len(order)), p.stem))


def _run(script: Path, workdir: Path) -> Path:
    expected = workdir / (script.stem + ".docx")
    cwd = os.getcwd()
    os.chdir(workdir)
    try:
        runpy.run_path(str(script), run_name="__main__")
    finally:
        os.chdir(cwd)
    if not expected.exists():
        raise RuntimeError("%s did not write %s" % (script.name, expected.name))
    return expected


def _previews(docs: list[Path], workdir: Path) -> dict:
    """PDF and PNG files per example stem, or {} when the tools are missing."""
    if os.environ.get("CLINIFY_DOCS_PREVIEWS", "1") == "0":
        log.info("CLINIFY_DOCS_PREVIEWS=0: previews skipped")
        return {}
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if not soffice or not pdftoppm:
        log.info("LibreOffice or pdftoppm not found: rendered previews skipped (documents still linked)")
        return {}
    try:
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(workdir)] + [str(d) for d in docs],
            check=True, capture_output=True, timeout=300,
        )
    except (subprocess.SubprocessError, OSError) as e:
        log.info("LibreOffice conversion failed (%s): previews skipped", e)
        return {}
    out: dict = {}
    for d in docs:
        pdf = d.with_suffix(".pdf")
        if not pdf.exists():
            log.info("no PDF for %s: preview skipped", d.name)
            continue
        n = PREVIEW_PAGES.get(d.stem, 1)
        try:
            subprocess.run([pdftoppm, "-png", "-r", "100", "-f", "1", "-l", str(n), str(pdf), str(workdir / d.stem)],
                           check=True, capture_output=True, timeout=120)
        except (subprocess.SubprocessError, OSError) as e:
            log.info("pdftoppm failed for %s (%s): preview skipped", pdf.name, e)
            continue
        pngs = sorted(workdir.glob(d.stem + "-*.png"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
        out[d.stem] = (pdf, pngs)
    return out


def on_files(files, config):
    docs_dir = Path(config["docs_dir"])
    src = Path(config["config_file_path"]).parent / "src"
    if src.is_dir() and str(src) not in sys.path:
        sys.path.insert(0, str(src))  # build from this checkout even when clinify is not installed
    workdir = Path(tempfile.mkdtemp(prefix="clinify-docs-"))
    scripts = _scripts(docs_dir)
    docs = [_run(s, workdir) for s in scripts]
    previews = _previews(docs, workdir)
    examples = []
    for s, d in zip(scripts, docs):
        entry = {"script": s, "docx": "%s/%s" % (OUT, d.name), "pdf": None, "pngs": []}
        files.append(File.generated(config, entry["docx"], abs_src_path=str(d)))
        if s.stem in previews:
            pdf, pngs = previews[s.stem]
            entry["pdf"] = "%s/%s" % (OUT, pdf.name)
            files.append(File.generated(config, entry["pdf"], abs_src_path=str(pdf)))
            for p in pngs:
                uri = "%s/%s" % (OUT, p.name)
                files.append(File.generated(config, uri, abs_src_path=str(p)))
                entry["pngs"].append(uri)
        examples.append(entry)
    _state["examples"] = examples
    _state["previews"] = bool(previews)
    return files


def _section(entry: dict) -> str:
    s: Path = entry["script"]
    code = s.read_text(encoding="utf-8")
    doc = code.split('"""')[1].strip() if code.startswith('"""') else ""
    title = TITLES.get(s.stem, s.stem.replace("_", " ").capitalize())
    lines = ["## %s" % title, "", doc, ""]
    links = ["[%s](%s)" % (Path(entry["docx"]).name, entry["docx"])]
    if entry["pdf"]:
        links.append("[PDF from LibreOffice](%s)" % entry["pdf"])
    links.append("[script](%s/%s)" % (GALLERY, s.name))
    lines += ["Download: " + " · ".join(links), ""]
    # the page is docs/rendered-examples.md, so these paths are relative to the docs root
    for i, uri in enumerate(entry["pngs"], 1):
        lines += ['![%s, page %d](%s){ loading=lazy .clinify-preview }' % (html.escape(title), i, uri), ""]
    lines += ["```python", code.rstrip(), "```", ""]
    return "\n".join(lines)


def on_page_markdown(markdown, page, config, files):
    if page.file.src_uri != PAGE or MARKER not in markdown:
        return markdown
    examples = _state.get("examples", [])
    if _state.get("previews"):
        note = ("The pictures are the first pages of each document as LibreOffice prints them, made "
                "while this site was built. LibreOffice substitutes a metrically compatible font where "
                "Courier New is not installed; Microsoft Word may differ slightly in line positions.")
    else:
        note = ("This build of the site had no LibreOffice, so only the documents are linked; the "
                "published site shows a picture of each document's first pages.")
    body = "\n".join(_section(e) for e in examples)
    return markdown.replace(MARKER, '!!! note "How these were made"\n    ' + note + "\n\n" + body)
