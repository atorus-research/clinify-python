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

## Session 2 — 2026-12-12 (scheduled run "clinify clean-room: implementation session 2")

Role: Implementer, following `clinify-cleanroom-spec/PROCESS.md` (tag `spec-v1`, commit `9d51cba`,
identical to `main`). Work items S1–S6 of the session brief, each committed and pushed to `main`.

### Sources consulted

| Source | What for |
|---|---|
| `clinify-python/QUESTIONS.md` (maintainer answers to Q-1…Q-7), `REVIEW_NOTES.md`, `STATUS.md`, this log | S1, S2 |
| `clinify-cleanroom-spec/PROCESS.md`, `reviews/README.md` (only; no `for-author-*.md` file was needed) | rules of the role |
| `spec/01-public-api.md`, `02-appearance-api.md` (whole) | S6 documentation |
| `spec/03` §3.2/§3.4, `04` §4.2/§4.6–4.9, `08` (numpy mentions) | S1: where numpy is used and what must stay vectorised |
| `spec/05` §5.2–5.3, `06` §6.7/§6.12/§6.13, `07` | S4 extraction method; S6 caveats and preview |
| `spec/09` §9.3–9.6 | S3–S5 (fixture format, tolerances, CI, licence report) |
| `inputs/requirements.md` (Python 3.10+, licences), `inputs/cases/README.md`, `*/program.R`, `*/data.csv` | S5 Python versions; S6 worked examples |
| `inputs/cases/*/r-clinify-word.pdf` | S4: geometry fixtures extracted from them |
| ECMA-376 Part 4 schemas | **not fetched**: `ecma-international.org` is still blocked (proxy 403). The schema test was rewritten to work with the coordinator's unmodified folder (see below) and checked on a synthetic schema set |
| XML 1.0 Recommendation (as recalled): `xml:space` takes `default` or `preserve`; `xml:lang`; XML Base `xml:base`; `xml:id` | S3: the small local declaration of the `xml:` attributes used to resolve the Part 4 schemas' location-less import |
| Python documentation (as recalled): `dataclasses` (3.11 rejects unhashable field defaults), `numbers.Integral`, `importlib.metadata`, `importlib.util.find_spec`, `contextvars`, `subprocess`, `argparse` | S1, S5, Python 3.11 fix |
| lxml documentation (as recalled): `etree.Resolver`, `resolve_string`, `XMLParser(no_network=True)`, `XMLSchema` | S3 |
| pypdf documentation (as recalled): `PdfReader`, `ContentStream(...).operations` | S4 |
| polars and numpy APIs (as recalled, checked by running them) | S1 adapters and both branches |
| GitHub Actions documentation (as recalled): `actions/checkout@v4`, `actions/setup-python@v5`, `actions/upload-artifact@v4`, `$GITHUB_STEP_SUMMARY`, secrets in `env` | S5 |
| PDF content-stream operators (general knowledge of the PDF format: `re`, `f`, `S`, `m`, `l`, `w`, `cm`, `q`/`Q`, `g`/`rg`/`k`, `Tf`, `Tj`/`TJ`, `Do`) | S4 rule and font extraction |

Not read: `reviews/counsel/`, any `reviews/` file other than `README.md`, `tools/`, any other
repository, any table-formatting or Word-writing library, the R packages named in PROCESS.md, the
earlier port. R was not run.

### Packages installed or used

| Package / tool | Version | Licence | Use |
|---|---|---|---|
| polars (+ `polars-runtime-32`) | 2.2.0 (reinstalled with pip; fresh container) | MIT | optional runtime; tests |
| numpy, pandas, pytest, lxml, pypdf | as in session 1 (pre-installed) | BSD-3 / BSD-3 / MIT / BSD-3 / BSD-3 | tests |
| A Python 3.13 venv **without numpy** (made with `uv`): polars 2.2.0, pytest 9.2.0, pluggy 1.7.0 (MIT), iniconfig 2.3.1 (MIT), packaging 26.4 (Apache-2.0 OR BSD-2-Clause), pygments 2.21.0 (BSD-2-Clause) | | | no-numpy tests and timings |
| A Python 3.11 venv (made with `uv`): pandas 3.1.2, numpy 2.4.6, polars 2.2.0, pytest 9.2.0, lxml 6.2.1, pypdf 7.3.1, python-dateutil 4.0.0 (Apache-2.0/BSD-3), tzdata 2026.6 (Apache-2.0) | | | reproducing the CI failure on 3.11 |
| uv | 0.11.32 (pre-installed) | MIT OR Apache-2.0 | creating the venvs only |
| poppler `pdftotext` | 24.02.0 (pre-installed) | GPL (tool, not a dependency; called as a program) | S4 word extraction, as 09 §9.3 prescribes |
| LibreOffice | 24.2.7.2 (pre-installed) | MPL-2.0 (tool, not a dependency) | rendering our case documents to check the comparison script |

No new runtime dependency. CI installs only the packages above (`ci/dependency-licences.md`).

### Knowledge used that is not from a listed source

- That Python 3.11's `dataclasses` rejects unhashable defaults and that `MappingProxyType` is
  unhashable there (diagnosed from the CI log, fixed with `default_factory`).
- That numpy registers its integer scalar types as `numbers.Integral` (used for type tests without
  importing numpy).
- That libxml2 cannot resolve an `xs:import` without `schemaLocation` and that an lxml resolver sees
  every schema location loaded through the parser (checked with a synthetic schema set).
- The PDF content-stream operators listed above (general PDF knowledge); that LibreOffice strokes
  table borders while the reference PDFs fill thin rectangles (observed).
- No knowledge of any table-formatting library was used.

### Work done

- **S1.** Q-1, Q-2, Q-3, Q-6, Q-7: markers replaced by comments citing the confirmed answers. **Q-4**:
  new `clinify/_vec.py` with a numpy branch and a plain-Python branch for every flag/index operation
  (break flags, group starts, forward-filled labels, row ranges); `paging`, `frames` (polars adapter,
  coerced comparisons) and `render/grid` use it; page rows are an int64 array with numpy, else a
  `range`; numpy moved from `dependencies` to the extras (`numpy`, `all`). `CLINIFY_NO_NUMPY=1` or
  `_vec.use_numpy(False)` forces the fallback. Tests: a `vec_mode` fixture runs pagination parity
  and case plans in both branches; `tests/test_without_numpy.py` checks that the three cases (pandas
  and polars input) give byte-identical parts (except `docProps/core.xml`) and identical previews in
  both branches, and that a child interpreter in which `import numpy` fails writes byte-identical
  documents and never loads numpy; test modules fall back to polars when pandas is absent. **Q-5**:
  `DocSpec.pitch` — one wrapped table keeps its pitches; a document of several tables uses
  `PitchSpec()` (library defaults) for its own titles and footnotes, in the writer and the preview;
  test `test_clindoc_titles_use_default_pitches`.
- **S2.** Package description (pyproject, package docstring, README) and the `when`, row-height
  `rule` and `unit` messages reworded; behaviour unchanged.
- **S3.** `tests/test_schema.py`: `SchemaLoader` compiles schemas offline from an unmodified folder,
  pointing location-less `xml:` imports at a local declaration, in memory only. Every XML part
  written is matched to a schema by root namespace; `word/*.xml` must validate against `wml.xsd`.
  The package parts (`[Content_Types].xml`, `*.rels`, `docProps/core.xml`) are defined in ECMA-376
  **Part 2** (OPC), not Part 4, so with the Part 4 folder alone they are listed as not validated;
  `CLINIFY_OOXML_SCHEMAS` accepts several folders (`os.pathsep`) so the Part 2 schemas can be added.
  If a non-WordprocessingML schema cannot be compiled offline (for example one that imports remote
  Dublin Core schemas), the test warns and lists the part instead of failing. A loader test on a
  synthetic schema set always runs and reproduces the coordinator's failure without the fix.
- **S4.** `examples/geometry.py` (`extract`, `compare`; also `python -m examples.geometry`) and
  `tests/fixtures/geometry/{demog,alt,listing}.json` (1/11/40 pages; 170/674/5786 words;
  22/172/1320 rule segments; SHA-256 of each source PDF recorded). Segments of one rule are joined
  before comparison. Sanity check against LibreOffice renderings of our documents: `demog` and
  `listing` match every word and rule within 0.5 pt (only the font differs: LibreOffice substitutes
  Liberation Mono); `alt` shows the known exact-row difference. `examples/README.md` documents the
  Word procedure.
- **S5.** `.github/workflows/ci.yml` (Python 3.10–3.14 not-slow; no-numpy job with polars only;
  slow job; licence job), `ci/licence_report.py` (standard library only), snapshot
  `ci/dependency-licences.md`. The first CI run found a Python 3.11 incompatibility from session 1
  (mapping defaults); fixed. Linearity test now fits time = a + b·pages (09 §9.5).
- **S6.** `docs/`: README, getting started, worked examples, appearance, options, caveats. Every
  code snippet was run.

### Timings (this sandbox; `write_clindoc` to memory, best of 3, no tracemalloc)

| Data | numpy | 10,000 rows / 800 pages | 10,000 pages |
|---|---|---|---|
| pandas | yes | 0.192 s | 0.437 s |
| polars | yes | 0.185 s | 0.431 s |
| polars | forced off (`CLINIFY_NO_NUMPY=1`) | 0.207 s | 0.472 s |
| polars | not installed (venv) | 0.187 s | 0.423 s |

Budgets (08 §8.6): 5 s for both; met with and without numpy. Peak traced memory for 10,000 rows:
4.5 MB with numpy, 8.4 MB without. Linearity fit with numpy: b = 0.045 ms/page, residuals ≤ 1.5 %.

### Questions raised

None. Q-4 and Q-5 answers implemented as given.

### Outcome

With numpy (Python 3.13 and 3.11): 182 passed, 1 skipped (schema validation, no schemas here).
Without numpy installed (Python 3.13, polars only): 127 passed, 30 skipped (the numpy branch of
`vec_mode`, numpy/pandas adapter tests, the numpy-vs-plain comparisons, schema validation).

## Session 3 — 2026-12-12 (scheduled run "clinify clean-room: implementation session 3 (review notes)")

Scope: `REVIEW_NOTES.md`, "Session 2 changes", items 1–3.

### Sources consulted

- `CLEANROOM.md`, `STATUS.md`, `REVIEW_NOTES.md` (this repository).
- `clinify-cleanroom-spec` (tag `spec-v1`): `spec/09-test-plan.md` §9.1 (the `listing` case program),
  `inputs/cases/listing/program.R` and `data.csv`; the `demog` and `alt` case data (to run the
  snippets). Nothing under `reviews/` or `tools/` was opened.
- Python and pip documentation only as needed; no web access was used.

### Packages installed or used

pandas 3.0.5, numpy 2.5.3, pytest 9.1.1 (already present); polars 2.2.0 installed with pip so the
polars snippet in `docs/examples.md` could run; the package installed editable (`pip install -e .`).

### Knowledge used that is not from a listed source

General Python only (a small `exec`-based runner for the Markdown code blocks). The study
placeholder `HLW-2208` and the new comments are my own.

### Work done

1. `docs/getting-started.md`, "A first listing": now the `listing` case of 09 §9.1 in the spec's
   call order — input `listing/data.csv`, variables `dat` and `ct`, the spec's column headers and
   widths, titles (`Protocol: CDISCPILOT01`, `Listing 16.2.7`, `Adverse Events`), footnote
   (`Source: ADAE`, `Run: 2026-12-07`) and output `py_listing.docx`; the input comment and the two
   inline comments are newly written. The later `pages()` snippet uses `ct` accordingly.
2. Study placeholder `XYZ-001` / `XYZ` replaced by `HLW-2208` in `docs/getting-started.md`
   (`tokens=` example and the `clindoc` title) and in `README.md`'s quick start; no other occurrence.
3. `src/clinify/paging.py`: the comment on `PlannedPage.__eq__` reworded. No code change.

Snippet check: a runner (kept outside the repository) executes every ```` ```python ```` block of
`docs/*.md` and `README.md` in order, one namespace per file, in a scratch folder holding copies of
the three case data sets (also under the file names the worked examples use) and a prelude that
defines the context tables the reference snippets assume (`t`, `t_demog`, `t_vitals`, `df`).
All 24 blocks ran.

Not changed (outside this session's scope): `docs/examples.md` §3 still uses its own file and
variable names (`adae.csv`, `ae`, `l_ae`) for the `listing` case.

### Outcome

`python -m pytest`: 182 passed, 1 skipped (schema validation, no schemas here).

## Session 4 (2026-12-12): review follow-up on `docs/examples.md`

### Sources consulted

- `CLEANROOM.md`, `STATUS.md`, `REVIEW_NOTES.md` ("Session 3 follow-up") in this repository.
- `clinify-cleanroom-spec` (tag `spec-v1`): `PROCESS.md`; `spec/09-test-plan.md` §9.1 (the three case
  programs); `inputs/cases/listing/program.R`; the three case `data.csv` files (to run the snippets).
  Nothing under `reviews/` or `tools/` was opened. No web access.

### Packages installed or used

pandas 3.0.5, numpy 2.5.3, pytest (present); polars 2.2.0 and the package (`pip install -e .`)
installed with pip in this fresh container.

### Knowledge used that is not from a listed source

General Python only (the `exec`-based Markdown block runner, rewritten in the scratch area).

### Work done

All three worked examples in `docs/examples.md` now use the names of 09 §9.1 instead of names of
their own; no new placeholders were needed:

- `write_case(x, path)` (parameter as in §9.1).
- `demog`: input `demog/data.csv`, variable `ct`, footnote `Program: t_demog.R` (the reference
  value), output `py_demog.docx`.
- `alt`: input `alt/data.csv`, variables `alt` and `ct2`, output `py_alt.docx`.
- `listing` (review item 1, lines 134-149 and 164): input `listing/data.csv`, variables `dat` and
  `ct`, output `py_listing.docx`; the polars line reads `listing/data.csv` into `dat`.

Snippet check: every ```` ```python ```` block of `docs/*.md` and `README.md` (23 blocks; the
session 3 entry's "24" appears to have been a miscount, as no block was added or removed since) ran
without error, one namespace per file, in a scratch folder holding the case data under
`demog/`, `alt/`, `listing/`, with a prelude defining the context tables the reference snippets
assume.

Not changed (outside this follow-up's scope): `docs/getting-started.md:179` still uses the footnote
`Program: t_demog.py`, and `README.md` and `docs/getting-started.md` keep their own names
(`df`, `listing.docx`, `t_demog`, `t_vitals`, `tables.docx`) in reference snippets.

### Outcome

`python -m pytest`: 182 passed, 1 skipped (schema validation, no schemas here).

## Session 5 (2026-12-12): Word check fixes, V2-V6 documents

### Sources consulted

- `CLEANROOM.md`, `STATUS.md`, `QUESTIONS.md`, `word-check/README.md` and the reports in
  `word-check/2026-12-12/` (coordinator's measurements in Word for Mac 16.115.3).
- `clinify-cleanroom-spec` (tag `spec-v1`): `PROCESS.md`, `QUESTIONS.md`, `inputs/standards.md`;
  `spec/05-layout.md` §5.5 (rows, rules, group padding), §5.9, §5.10; `spec/06-docx-writer.md` §6.2,
  §6.4, §6.6, §6.7, §6.9, §6.11; `spec/09-test-plan.md` §9.4; `spec/01-public-api.md` §4.4;
  `spec/04-pagination.md` §4.7. Nothing under `reviews/` or `tools/` was opened. No web access.
- ECMA-376 Part 1 (from knowledge of the standard; no copy could be fetched): §17.6.17 `sectPr`
  (document final section properties, child of `w:body`), §17.6.18 `sectPr` (section properties in a
  paragraph's `w:pPr`, ending a section there), §17.6.22 `type` (section break type, default
  `nextPage`); §17.4.66 `tcBorders` and its conflict rule; the `CT_TcBorders` and `CT_TcPr` element
  order (for the diagnostic documents).

### Packages used

Python 3.13.18, pandas 3.0.5, numpy 2.5.3, pypdf 6.17.0, poppler `pdftotext` 24.02.0,
LibreOffice 24.2.7.2 (all present). Python's `xml.etree.ElementTree`, `zipfile`, `argparse`.

### Knowledge used that is not from a listed source

General Python only.

### 1. Extra last page (fixed)

Cause: the writer followed 06 §6.2 literally and put `w:sectPr` in the final paragraph's `w:pPr`.
By ECMA-376 §17.6.18 a paragraph-level `w:sectPr` marks the end of a section at that paragraph; the
properties of the document's last section are the body-level `w:sectPr` of §17.6.17 (the section
06 §6.2 itself cites). The documents therefore had two sections: the content, ended (with the
default `nextPage` break, §17.6.22) by the final paragraph, and an empty last section with no
properties of its own. Word gave that section its default page (US Letter portrait, 612 × 792 pt)
and the header and footer inherited from the first section (cut off, since the tables are A4
landscape width), and counted it in `NUMPAGES`: exactly the coordinator's observation.
LibreOffice drops an empty last section, which is why it did not show the page.

Fix (`src/clinify/docx/writer.py`, `_write_body`): the body ends `…</w:tbl><w:p/><w:sectPr>…</w:sectPr>`.
The final paragraph stays (it ends the last table, as before, and was already in the content
section, so the layout of the content does not change); it no longer carries the section
properties. Raised as Q-8 so the spec text (06 §6.2, 09 §9.2 "sectPr in the last paragraph") can be
corrected.

Tests: `tests/test_docx.py::test_single_final_section` (new) and the helper
`assert_single_final_section`, used by the case and multi-table tests: exactly one `w:sectPr`, the
last child of `w:body`, none inside a `w:pPr`, preceded by the final paragraph without a page
break. The old assertions looked for the `w:sectPr` inside the last paragraph and so endorsed the
bug.

### 2. Rule positions (not fixed: question Q-9)

From the reports: every word is within 0.5 pt, so Word gives the rules the reference's space. Only
the drawn position of rules that are the `w:bottom` border of row 2 or 3 of a table differs (row 2:
1.00 pt higher, `alt` 0.75; row 3: 2.00 pt higher), while bottom borders of row 1 and all top
borders match. ECMA-376 §17.4.66 does not say where on a shared row edge a border is drawn or which
row's height holds it, so the standard does not explain the offset. The calibration constants of
05 §5.9 cannot fix it: moving the rule relative to the text above and below at once needs different
markup, and the offset grows with the row index. 06 §6.6 requires each rule on exactly one side of
one row, so writing the rule as the top border of the row beneath (or on both sides) is a change the
spec does not allow. Question Q-9 written; the writer is unchanged. To answer it with
measurements, `examples/word_checks.py` writes three variants of a `listing`-like table
(`r1_rule_a_bottom` = current markup, `r1_rule_b_top`, `r1_rule_c_both`) and `measure` reports each
rule's top against the text above it. In LibreOffice the three variants render identically.

### 3. V2-V6 documents

`examples/word_checks.py write [SPEC_DIR]` writes to `examples/out/word-checks/` (git-ignored, like
the case outputs) the documents below and a generated `README.md` stating what to measure in each;
`measure ITEM PDF [--json]` measures a PDF that Word exported (words via `pdftotext -bbox`, rules
via the content stream, reusing `geometry.py`; `extract_shapes` gained a `max_height` parameter,
default unchanged, so V5 can see rules up to 12 pt).

| Document | Item | Automatic measurement |
|---|---|---|
| `v2_auto_page` | V2: `clin_auto_page`, 30 groups of 3-8 two-line rows and group G16 of 80 rows, under a group label and two-row header | pages start at group boundaries except inside G16; label and header on every page; no row divided; first/last row of each page (where Word divides G16) |
| `v3_header_leading` | V3: three-line header labels at `header_leading` 0.8, 1.0, 1.2 | line distances against f × the 1.0 distance, ±0.25 pt |
| `v4_header_footer` | V4: titles (3 lines) and footnotes (2 lines) on US Letter, 36 pt header/footer | title, footnote and footnote-rule tops against the distances (offsets from the reference); repair prompt recorded by hand |
| `v5_rule_widths` | V5: 0.25/1/6/12 pt × solid/double/dotted/dashed, as top and bottom borders | line thickness per rule, pieces and dash patterns; solid/dotted/dashed judged at ±0.25 pt, double recorded |
| `v6_demog_base0`, `v6_demog_base5` | V6: `demog` with `GROUP_PAD_BASE` 0 and 5 | extra space above each padded row; the Word settings investigation stays manual |

Checked here against LibreOffice renderings (only to exercise the measurements): V2, V4, V5, V6
and R1 pass; V3 fails for leading 0.8 (LibreOffice puts the first two lines 7.15 pt apart), which
is the kind of difference V3 exists to find in Word. `tests/test_word_checks.py` (new) writes all
documents and checks their structure, the R1 border variants and that V6 restores the constant.

### 4. Cases

`python examples/run_cases.py`: 1, 11 and 40 pages planned and printed by LibreOffice. Geometry
against LibreOffice PDFs as before: `demog` and `listing` differ only in the substituted font, `alt`
shows the known exact-row difference (566 lines, the same count as with the session 4 writer).

### Outcome

`python -m pytest`: 181 passed, 6 skipped (schema validation; polars-only tests, polars not
installed in this container).
