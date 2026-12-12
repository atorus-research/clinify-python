"""Write the three case documents into examples/out/ and check their page counts.

    python examples/run_cases.py [path/to/clinify-cleanroom-spec]

Page counts are checked against the plan (planned pages + footnote page).  If
LibreOffice (``soffice``) is on the PATH the documents are also converted to PDF and the
printed page counts checked; Microsoft Word remains the reference (spec 09 §9.4).
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE.parent / "tests")]

from cases import BUILDERS, write_case  # noqa: E402

EXPECTED = {"demog": 1, "alt": 11, "listing": 40}


def _pdf_pages(path: pathlib.Path) -> int:
    if shutil.which("pdfinfo"):
        info = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, check=True).stdout
        return int(next(l for l in info.splitlines() if l.startswith("Pages:")).split()[1])
    from pypdf import PdfReader  # test-only dependency (BSD-3-Clause)

    return len(PdfReader(str(path)).pages)


def main() -> int:
    spec = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent / "clinify-cleanroom-spec"
    inputs = spec / "inputs"
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    ok = True
    for name, build in BUILDERS.items():
        ct = build(inputs)
        path = out / f"py_{name}.docx"
        write_case(ct, path)
        planned = len(ct.pages()) + (1 if ct.spec.footnote_page else 0)
        status = "ok" if planned == EXPECTED[name] else "MISMATCH"
        ok &= status == "ok"
        print(f"{name}: {path.name}, {planned} pages planned (expected {EXPECTED[name]}) {status}")
    soffice = shutil.which("soffice")
    if soffice:
        docs = [str(out / f"py_{n}.docx") for n in BUILDERS]
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out), *docs],
                       check=True, capture_output=True, timeout=300)
        for name in BUILDERS:
            pages = _pdf_pages(out / f"py_{name}.pdf")
            status = "ok" if pages == EXPECTED[name] else "MISMATCH"
            ok &= status == "ok"
            print(f"{name}: LibreOffice prints {pages} pages {status}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
