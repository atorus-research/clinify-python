# Examples and verification tools

| Script | What it does |
|---|---|
| `run_cases.py` | Writes the three case documents (`demog`, `alt`, `listing`, spec 09 §9.1) to `examples/out/py_<case>.docx` and checks their planned page counts. If LibreOffice is installed it also converts them to PDF and checks the printed page counts. |
| `geometry.py` | Extracts reference geometry from the case PDFs into `tests/fixtures/geometry/*.json`, and compares a PDF exported by Microsoft Word with those fixtures (spec 09 §9.3–9.4). |

Both find the specification repository at `../clinify-cleanroom-spec`, or at `$CLINIFY_SPEC_DIR`.

## Checking a Word-exported PDF (09 §9.4, step 2)

Needs Python 3.10+, `pypdf` (BSD-3-Clause) and poppler's `pdftotext` on the PATH
(macOS: `brew install poppler`; Windows: a poppler build or `conda install -c conda-forge poppler`).

1. `python examples/run_cases.py` writes `examples/out/py_demog.docx`, `py_alt.docx`, `py_listing.docx`.
2. Open each in Microsoft Word (it must open without a repair prompt) and export it to PDF
   (File › Save As › PDF), for example as `word_demog.pdf`.
3. Compare, from the repository root:

   ```
   python examples/geometry.py compare demog path/to/word_demog.pdf
   python examples/geometry.py compare alt path/to/word_alt.pdf
   python examples/geometry.py compare listing path/to/word_listing.pdf
   ```

   or equivalently `python -m examples.geometry compare demog path/to/word_demog.pdf`.
   Add `--json` for a machine-readable report. The exit status is 0 when the PDF matches.

The checks and tolerances are those of 09 §9.4: same page count; per page, the same words, each on
the same line and with its left edge and top within ±0.5 pt of the reference (positions are compared
for every word the two pages share, also on a page where some words differ; the differing words are
listed separately); each non-white rule
(filled rectangle at most 2.5 pt high, segments of one rule joined) with the same colour and its top
and both ends within ±0.5 pt; Courier New for all visible text, at the reference's sizes. If a check
fails, adjust only the calibration constants in `src/clinify/defaults.py` (05 §5.9), record the change
and the measurement in `IMPLEMENTER_LOG.md`, and run again.

`demog` has group-padded rows, which the library pads by exactly `size`, about 5 pt less than the
reference (Q23). `compare` therefore expects each word or rule in the body table with `k` padded rows
at or above it on its page 5k pt higher than the reference, with a vertical tolerance of
±(0.5 + 0.2k) pt (09 §9.4 step 2, 05 §5.10); the page header and footer and items above the first
padded row are compared unchanged. `--no-pad-allowance` switches this off (to compare a PDF of the
reference itself).

LibreOffice renderings can be compared the same way, but only as an indication: LibreOffice does not
add the bottom cell margin to exact-height rows as Word does, so `alt` differs, and it substitutes
another monospaced font when Courier New is not installed.

## Word verification items V2-V7

`examples/word_checks.py` writes the test documents for the Word verification items of 09 §9.4
and measures the PDFs that Word exports from them:

```
python examples/word_checks.py write [path/to/clinify-cleanroom-spec]
python examples/word_checks.py measure v3_header_leading path/to/v3_header_leading.pdf [--json]
```

`write` puts the documents and a generated `README.md` in `examples/out/word-checks/`; the README
says, for each document, what to check in Word and what `measure` reports. The specification
directory is needed only for V6 (`demog` data). The `r1_rule_*` documents are a diagnostic for
`QUESTIONS.md` Q-9, not part of 09 §9.4.

## Regenerating the fixtures

Only needed if the reference PDFs change:

```
python examples/geometry.py extract [path/to/clinify-cleanroom-spec]
```

Each fixture records the SHA-256 of its source PDF and the tool versions used; the test
`tests/test_geometry.py` checks the hashes and, when poppler is installed, that extraction
reproduces the fixtures.
