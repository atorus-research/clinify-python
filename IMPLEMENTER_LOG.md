# Implementer log

## Session 1 — 2026-12-12 (scheduled run "clinify clean-room: implementation session 1")

Role: Implementer, following `clinify-cleanroom-spec/PROCESS.md` (tag `spec-v1`, commit
`9d51cba`, identical to `main`).

### Sources consulted

| Source | What for |
|---|---|
| `clinify-cleanroom-spec/PROCESS.md`, `README.md`, `CLEANROOM.md` (this repo) | rules of the role |
| `spec/README.md`, `01`–`09`, `design-rationale.md` (first half) | the whole implementation |
| `QUESTIONS.md` (spec repo), Q1–Q20 | settled behaviour (pagination defect Q1, defaults Q3/Q12, footnote page Q18, page fields Q20, etc.) |
| `inputs/requirements.md`, `inputs/standards.md` | requirements, defaults, performance budgets |
| `inputs/cases/README.md`, `*/program.R`, `*/data.csv` | the three case programs translated in `tests/cases/` |
| `inputs/cases/*/r-clinify-word.pdf` | page counts and word positions, compared with `pdftotext -bbox` against LibreOffice renderings of this library's output (indicative only; Word is the reference) |
| `inputs/clinify-reference/*.txt` | argument lists and behaviour of the clinify functions |
| `inputs/pagination-fixtures/` (`r_pagination.json`, CSVs, generator script read as a description of the scenarios) | pagination parity tests |
| `reviews/README.md` | read only to confirm what may be read; no `for-author-*.md` file was needed |
| ECMA-376 Part 1/2/4, [MS-OI29500] | element names, ordering and attribute values of the markup. **Not fetched**: `ecma-international.org` is blocked by this sandbox's network policy, so the markup follows the spec's own citations and examples (06) and the author's recollection of the standard's schema ordering (e.g. `tcPr`, `pPr`, `rPr` child order). Schema validation is therefore not yet run (see STATUS.md) |
| Python 3.13 standard library documentation (as recalled): `zipfile` (`ZipFile.open(..., "w", force_zip64=True)`, `ZipInfo.compress_level`), `contextvars`, `dataclasses`, `html`, `xml.etree` | writer, option registry, tests |
| pandas / polars / numpy APIs (as recalled, checked by running them) | data adapters |

Not read: `reviews/counsel/`, any other `reviews/` file, `tools/`, any other repository, any
table-formatting or Word-writing library, the R packages named in PROCESS.md, the earlier port.
R was not run.

### Packages installed or used

| Package | Version | Licence | Use |
|---|---|---|---|
| numpy | 2.5.3 (pre-installed) | BSD-3-Clause | runtime (required, Q-4) |
| pandas | 3.0.5 (pre-installed) | BSD-3-Clause | optional runtime; tests |
| polars | 2.2.0 (installed with pip; pulls `polars-runtime-32` 2.2.0, same licence) | MIT | optional runtime; tests |
| pytest | 9.1.1 (pre-installed) | MIT | tests |
| pypdf | 6.17.0 (pre-installed) | BSD-3-Clause | test helper fallback for counting PDF pages (`examples/run_cases.py`) |
| lxml | 6.1.3 (pre-installed) | BSD-3-Clause | schema test only, when schemas are supplied |

Tools used outside Python for checking only (not dependencies): poppler `pdftotext`/`pdfinfo`,
LibreOffice (`soffice --convert-to pdf`), Chromium via the pre-installed Playwright (screenshots of
the HTML preview).

### Knowledge used that is not from a listed source

- General Python, XML and ZIP programming knowledge.
- Recollection of ECMA-376 schema child-element ordering (the standard itself is an allowed source
  but could not be downloaded in this session).
- That LibreOffice does not add the bottom cell margin to exact-height rows the way Word does
  ([MS-OI29500] 2.1.180 d, cited by the spec); observed, not looked up.
- No knowledge of any table-formatting library's API or structure was used; the design follows
  spec 01–03 directly.

### Questions raised

Q-1 to Q-7 in `QUESTIONS.md` (spanner-rule border refinement, widths with nothing left for unnamed
columns, registered house style laid over the library's, numpy as required dependency, title pitch
in multi-table documents, what `clinify_*_default` resets, mixed 2/3-part title lines).

### Outcome

Milestones M1–M5 completed; 133 tests pass, 1 skipped (schema validation). See `STATUS.md`.
