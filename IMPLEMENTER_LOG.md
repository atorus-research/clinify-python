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

## Session 6 (2026-12-13): Q-9 rule markup; comparison of shared words

### Sources consulted

- `CLEANROOM.md`, `STATUS.md`, `QUESTIONS.md` (Q-8 and Q-9 answered), `word-check/README.md`
  (runs 1 and 2, including the run 1 correction) and the run 2 reports in
  `word-check/2026-12-12-run2/` (`demog.txt`, `alt.txt`, `listing.txt`, `r1_rule_*.txt`).
- `clinify-cleanroom-spec` (tag `spec-v1`): `PROCESS.md`; `spec/05-layout.md` §5.4, §5.5 (rows,
  rules, label row), §5.6, §5.9, §5.10; `spec/06-docx-writer.md` §6.3-§6.6. `reviews/README.md` and
  the `for-author-*.md` files were not needed and not opened; nothing else under `reviews/`, and
  nothing under `tools/`. No web access.
- ECMA-376 Part 1 (from knowledge of the standard): §17.4.66 `tcBorders` (its conflict rule);
  `CT_TcBorders` element order (top before bottom).
- The reference geometry fixtures `tests/fixtures/geometry/*.json` (generated in session 4 from the
  input pack's reference PDFs).

### Packages used

Python 3.13.18, numpy 2.5.3, pandas 3.0.5, pypdf 6.17.0, poppler `pdftotext` 24.02.0, LibreOffice
(case page counts and an indicative comparison only). Python's `dataclasses`, `xml.etree`,
`zipfile`.

### Knowledge used that is not from a listed source

General Python only. Word's behaviour is taken only from the coordinator's measurements.

### 1. Q-9: rule markup (changed to "both sides")

**A model that explains every run 2 offset.** From the R1 reports and the case reports:

- A `w:top` border takes its width above the cell's content: R1 variants B and C put the text below
  the label rule 9.00 pt below the rule's bottom (the row's 9 pt top margin), against 8.00 in A;
  `above_header` and the footnote rules (top borders) have always matched the reference.
- A `w:bottom` border takes no space: Word draws it from the row's lower edge down into the row
  beneath, over that row's top cell margin. The text beneath moves only when that margin is
  narrower than the line (body rows, margin 0: the text starts below the line, as in the reference).
  So under markup A each between-row rule over a row with a top margin of at least 1 pt loses 1 pt,
  and everything below it moves up by 1 pt.

Applied to the reference positions, this predicts the Word positions of run 2 (markup A): rules
`demog` 96.05 (unchanged) and 130.55; `listing` 95.05, 119.30, 143.55; `alt` 102.80, 130.80
(measured 131.05); words: `demog` header row 2 −1, body −2; `listing` header row 1 −1, row 2 −2,
body −2; `alt` header −1, body −1. Checked word by word (scratch script, not committed: every word
the run 2 reports list, matched to its reference word in the fixtures, and every fixture word the
reports do not list): all 151 / 505 / 5186 listed words of `demog` / `alt` / `listing` are within
0.27 pt of the model, and no unlisted word is one the model says should move by more than 0.5 pt.
The remaining ±0.25 pt is Word's rounding of body row heights; it does not depend on the markup.

**Choice: C, both sides.** R1 shows B and C at the same positions (label 96.30, under-spanner 121.55,
under-header 146.55, text 4.75 below the under-spanner rule), both 1 or 2 pt lower than A, i.e.
with the rules taking their space as in the reference (05 §5.5.2). The measurements do not
distinguish B from C; C is chosen because:

- the bottom border stays, so a rule is still drawn where the row beneath is not the one written
  after it: on a page that Word starts under `clin_auto_page`, the repeated header rows are
  followed by a body row that has no top border (there the line is drawn as in A; with body top
  margin 0 the text is still placed below it, so only a non-zero `rule_to_body` would sit 1 pt
  higher on such pages; V2 will show it);
- a cell beneath that does not lie wholly under one rule (possible with header depth 3 or more)
  still has the line drawn above it;
- the two borders on the edge are identical, so §17.4.66's conflict rule cannot change what is
  drawn, which was the reason 06 §6.6 asked for one side only;
- it is how the reference documents appear to be marked up (05 §5.5.5).

**Change.** `src/clinify/docx/writer.py`: `ruled_spans`, `carry_rules`, `chain_rows`. Every table
(body tables and the title/footnote tables of the page header and footer) is written with each
row carrying the rules of the row above: a cell gets the rule as its `w:top` border when every
cell above it has that same rule as its `w:bottom` border; a cell with a top rule of its own
(`above_caption`) keeps it. Affected rules: `under_group_label` (onto the first header row),
`under_spanners` (onto the cells under the ruled columns of the next header row), `under_header`
(onto the first body row of each planned page) and `end_of_body` (onto the caption row, unless it
has `above_caption`). `above_header`, `above_footnotes`, `above_footnote_page`, `above_caption`
were already top borders; `under_titles` and an `end_of_body` with no caption have no row beneath
and stay bottom borders. The header XML cache now also keeps the rule spans of the last header row.
Nothing else in the documents changes. Tests: `test_docx.py::test_listing_rules` (updated: header
row 1 now has the black label rule on top; under-spanner rule on top of "Arm", "Term", "Start",
"End" only; under-header rule on top of the first body row; no borders below),
`test_between_row_rules_on_both_sides`, `test_carry_rules_partial_cover` (new).

**Predicted positions with markup C** (model above, compared with the fixtures, tolerance 0.5 pt):

| Case | Rules (reference tops) | Words, predicted offset from the reference |
|---|---|---|
| demog | above-header 70.78, spanner 96.05, header 131.55, footnote 548.98: all at the reference | 60 at 0.00, 84 at +0.25, 7 at −0.25 (of the 151 that were off); all others unchanged (within 0.5 already) |
| alt | footnote page 70.78, label 102.80, header 131.80 (± 0.25: run 2 drew the A rule 0.25 below the model), footnote 548.98 | 485 at 0.00, 20 at +0.25 |
| listing | label 95.05, under-spanner 120.30, header 145.55, footnote 548.98 | 2549 at 0.00, 2390 at −0.25, 52 at −0.27, 195 within ±0.02 |

So every word and rule is predicted within 0.27 pt of the reference, and `geometry.py compare`
should pass on all three cases in Word. The model rests on R1 (a `listing`-like table) for the
behaviour of C; the case documents add the `demog` spanner over only some columns (the "Placebo"
cell has no top rule; with bottom vertical alignment its text should still line up with the ruled
cells, as R1's unruled "Severity" cell did) and `alt`'s exact-height first body row (the top
border should take 1 pt of the 14 pt row, as the reference's "content area 13.0" in 05 §5.5.3
shows). If either differs, B would differ the same way, so no further candidate documents are
written; the next Word run of the case documents decides.

**Spec text.** 06 §6.6 ("exactly one side of one row", and the table of sides) no longer describes
the writer for rules with a row beneath; per the Q-9 answer the writer uses the markup Word showed
to match. The coordinator may want the spec text corrected, as for Q-8.

### 2. `examples/word_checks.py`

R1 now starts from the writer's output: `r1_rule_c_both` is written unchanged, `r1_rule_a_bottom`
(the old markup, kept as the control) and `r1_rule_b_top` are rewritten from it by
`rule_sides(document_xml, side)` (replaces `move_rules`). README texts updated. Tests:
`test_word_checks.py::test_r1_variants` (same expectations), `test_rule_sides_round_trip` (new).

### 3. `examples/geometry.py compare`: shared words compared when a page's words differ

Before, word positions were compared only on a page whose words matched the reference exactly
(run 1 correction). Now the differing words are still reported as "words missing" / "words not in
the reference", and every word the two pages share is compared: a text that occurs equally often on
both pages is paired as before (by line, then left edge); one that occurs a different number of
times is paired nearest first (`_nearest_pairs`), the leftovers being the counted ones. Line numbers
are compared only when the pages have the same words (an extra line renumbers those below it).
Docstring and `examples/README.md` updated. Tests: `test_geometry.py::
test_positions_compared_when_words_differ` (a wrong page total plus a moved word: both reported,
no line errors), `test_nearest_pairs_for_repeated_text` (new).

### 4. Cases and checks

`python examples/run_cases.py`: 1, 11, 40 pages planned and printed by LibreOffice.
`python examples/word_checks.py write`: all twelve documents written (outputs are git-ignored; the
coordinator regenerates them). LibreOffice comparison of `alt` unchanged in size (577 report lines
before and after; LibreOffice renders A, B and C alike).

### Outcome

`python -m pytest`: 186 passed, 6 skipped (schema validation; polars-only tests, polars not
installed). Performance tests pass (traced: 0.89 s / 0.76 s for 10,000 rows / 10,000 pages).

## Session 7 (2026-12-13): spec-v2 (Q21-Q23), padding exactly `size`, comparison allowance, V7

Scheduled run "clinify clean-room: implementation session 7 (spec-v2: padding, V7)". Specification
now tag `spec-v2` (revision 4).

### Sources consulted

- `CLEANROOM.md`, `STATUS.md`, `QUESTIONS.md` (Q-10 answered), `word-check/README.md` (runs 1-3,
  "V4 and V6 by hand", "V6, Word on its own"). The run 3 report files were not needed.
- `clinify-cleanroom-spec` at tag `spec-v2` (= `main`, `b6b641a`): `PROCESS.md`;
  `git diff spec-v1 spec-v2 -- spec` (01 §4.10, 03 §3.5.1, 05 §5.5.2, §5.5.4, §5.5.5, §5.9, §5.10,
  06 §6.2, §6.6, 09 §9.2, §9.4 step 2 and V6/V7, `README.md` A19, `design-rationale.md` §4 and §6,
  `AUTHOR_LOG.md` revision 4); `QUESTIONS.md` Q21-Q23 and "Coordinator notes on round 4".
  Nothing under `reviews/` (the `for-author-*.md` files were not needed) and nothing under `tools/`.
  No web access.
- ECMA-376 Part 1 (from knowledge of the standard, already cited in earlier sessions): §17.4.66
  `tcBorders`; §17.6.17 body-level `w:sectPr`.
- The reference geometry fixtures `tests/fixtures/geometry/demog.json` (for the padded rows' tops).

### Packages used

Python 3.13.18, numpy 2.5.3, pandas 3.0.5, pypdf 6.17.0, poppler `pdftotext` 24.02.0, LibreOffice
(page counts and indicative renderings only). Python's `dataclasses`, `statistics`, `xml.etree`,
`zipfile`.

### Knowledge used that is not from a listed source

General Python only. Word's behaviour is taken only from the coordinator's measurements.

### 1. Check against the revised text (Q21, Q22)

- **06 §6.2, 09 §9.2 (Q21).** Unchanged since session 5 and matching: one `w:sectPr`, last child of
  `w:body`, after an empty `<w:p/>`; `test_docx.py::test_single_final_section` checks it.
- **06 §6.6 (Q22).** The writer already wrote between-row rules on both sides (session 6). One
  difference found: **one rule per boundary at the caption.** `above_caption` was written only as
  the caption cell's top border, with the last body row keeping `end_of_body` (or nothing) as its
  bottom border. Now, on a page with a caption, when `above_caption` is set it is the rule of that
  boundary on both sides (bottom of each last-body-row cell, identical top of the caption cell), and
  `end_of_body` is not written there; `end_of_body` alone is still carried onto the caption
  (`render/grid.py`, `_body_rows`). Without a caption `end_of_body` stays on the table's outer edge.
- **03 §3.5.1 step 5.** The copy of a between-row rule onto the cells below (`rule_above`) belonged
  to the writer only. `ruled_spans`, `carry_rules` and `chain_rows` moved from `docx/writer.py` to
  `render/grid.py`, and `PageGrid.rows` now yields the rows with the copies applied, as the model
  describes (`PageGrid.raw_rows()` keeps the rows as assigned). The writer uses the same functions
  (it still chains its cached header rows itself); the move does not change its output. The HTML preview draws each rule from one side, which with `border-collapse` shows the
  same single line; it is unchanged.
- **05 §5.5.5** (label rule on both sides) and the "same columns" detail of 06 §6.6 already matched
  (`test_listing_rules`, `test_carry_rules_partial_cover`).
- Tests: `test_docx.py::test_one_rule_per_caption_boundary`, `test_outer_edge_rules_one_side`;
  `test_appearance.py::test_grid_rows_carry_rules_below_to_cells_beneath` (new).

### 2. Q-10 / Q23: `GROUP_PAD_BASE` removed

`defaults.GROUP_PAD_BASE` deleted (05 §5.9 no longer lists it). A padded row's top cell margin is
`space_above` (0 in the house style) + `size`: `demog` padded rows now have 180 twips (9 pt).
Tests updated: `test_docx.py::test_demog_rows` (180 instead of 280),
`test_appearance.py::test_spacing_functions_override_looks` (9 instead of 14). `docs/examples.md`
says the padding is exactly `size` and about 5 pt less than in R's output.

### 3. Comparison allowance (09 §9.4 step 2, 05 §5.10)

`examples/geometry.py`: `PADDED_ROWS` gives the reference tops of the padded rows per case and
page (`demog` page 1: 183.58, 239.10, 294.62, the first lines of groups 2-4; less 5k pt they are 05
§5.10's 178.58, 229.10, 279.62). `padded_above(pads, body_bottom, top)` is k: the padded rows whose
top is at most 1 pt below the item's top (its own row counts), and 0 for an item below the bottom of
the body area (595.3 − 70.85 pt in the cases, so the page footer is never shifted; the page header
and column header lie above every padded row). `compare(..., allowance=pad_allowance(case))` then
expects each word's and rule's top at reference − 5k pt with a vertical tolerance of tolerance +
0.2k; left edges and rule ends keep the plain tolerance. The command applies it by default and has
`--no-pad-allowance` (to compare a PDF of the reference itself); `alt` and `listing` have no padded
rows and are compared as before. Docstring and `examples/README.md` updated.

No other test compares against the reference geometry (the self-comparison test compares the
fixtures with themselves, without an allowance). Tests (`test_geometry.py`, new):
`test_padded_rows_are_reference_rows`, `test_padded_above_counts`,
`test_pad_allowance_accepts_library_positions` (the reference with every body item moved by 5k pt
passes with the allowance and fails without; the reference itself fails with it),
`test_pad_allowance_tolerance_grows_per_row` (k = 0..3: 0.45 + 0.2k passes, 0.55 + 0.2k fails;
left edges ±0.5), `test_pad_allowance_leaves_header_and_footer_unchanged`,
`test_pad_allowance_for_rules_in_the_body`; `test_command_line` now passes the reference with
`--no-pad-allowance` and checks that it fails without.

Indication (LibreOffice rendering of `py_demog.docx`, not Word): with the allowance every word and
rule is within tolerance; the only report line is LibreOffice's substitute font.

### 4. `examples/word_checks.py`: V6 closed, V7 added

- **V6.** `v6_demog_base0` / `v6_demog_base5` replaced by `v6_demog` (the writer's output, now the
  same markup as `base0`). `measure v6_demog` now checks that each of the three padded rows takes
  9 ± 0.5 pt more than the unpadded pitch (run 3 measured 8.75-9.00 for `base0`).
- **V7** (`v7_bottom_edge.docx`, US Letter landscape). Two pages, three title lines with
  `under_titles = Rule(1)`, and on each page a five-row table with `end_of_body = Rule(1)` and no
  caption: table 1 auto row heights, table 2 exact 14 pt body rows. `measure v7_bottom_edge` checks
  each rule's top against the bottom of the last row within 0.5 pt and prints the offset: titles and
  table 1 = last line top + measured row pitch; table 2 = bottom of the under-header rule (where the
  first body row starts, 05 §5.5.2) + 5 × 14 pt, because text in an exact row need not sit at its
  top (the line-based value is printed as a note); it also checks that table 2's rows are 14 pt.
- Indication (LibreOffice, not Word): titles and table 1 within 0.01 pt; table 2's rule 1.00 pt
  higher than the row bottom (LibreOffice draws the bottom border inside the exact-height row; the
  text is 0.8 pt below each row top). Whether Word does the same is what V7 decides; if it does, the
  offset goes to `QUESTIONS.md` per 09 §9.4 V7 and the markup stays until then.
- Tests (`test_word_checks.py`): `test_v6_padding_exactly_size`, `test_measure_v6`,
  `test_v7_markup`, `test_measure_v7` (new); `test_v6_constant_restored` removed.

### 5. Cases and outcome

`python examples/run_cases.py`: 1, 11, 40 pages planned and printed by LibreOffice.
`python examples/word_checks.py write`: v2-v5, v6_demog, v7_bottom_edge and the three r1 documents.
`python -m pytest`: **198 passed, 6 skipped** (schema validation; polars-only tests, polars not
installed). Performance (traced): 1.19 s / 1.00 s for 10,000 rows / 10,000 pages (budget 10 s with
tracing).

### Questions

None new. The spec text was clear on every point used here.

## Session 8 (2026-12-13): V7 closed by Q-11 (measure records Word's exact-row offset)

Scheduled run "clinify clean-room: implementation session 8 (Q-11, V7 measure)". Specification tag
`spec-v2`; spec `main` adds only `QUESTIONS.md` Q24.

### Sources consulted

- `CLEANROOM.md`, `STATUS.md`, `QUESTIONS.md` (Q-11 answered), `word-check/README.md` (run 4) and
  `word-check/2026-12-13-run4/v7_bottom_edge.txt`.
- `clinify-cleanroom-spec` `main`: `PROCESS.md` (Implementer role), `QUESTIONS.md` Q24. Nothing
  under `reviews/` or `tools/`. No web access; no other sources.

### Change

- **Writer unchanged** (Q-11 / Q24: leave the rule where Word draws it). Only `examples/` and
  `tests/` changed.
- `examples/word_checks.py`, `measure v7_bottom_edge`: new helper `_q11` gives the expected top of
  a bottom-outer-edge rule. Auto row heights (titles, table 1): the row boundary, as before. Exact
  row heights (table 2, both the layout-based judgement and the text-based note): the row boundary
  minus the rule's measured thickness. Tolerance unchanged (0.5 pt). Every line says which
  expectation applied ("auto rows" or "exact rows, Q-11"); the closing note cites Q-11 / spec Q24
  instead of asking for a question. README text for V7 updated accordingly.
- With the run 4 values: table 2 rule top 171.33 against 172.30 − 1.00 = 171.30 → PASS (was −0.97,
  FAIL). The text-based note for table 2 still differs by −0.75 (it is recorded only, as before).
- Tests (`test_word_checks.py`): `_v7_page` now draws table 2's rule one thickness above the
  boundary (Word's behaviour); `test_measure_v7` checks the expectation labels and that a
  compensated rule (on the boundary) is now reported +1.00; new `test_measure_v7_word_run4` builds
  both pages from the run 4 numbers and expects PASS (layout line: "rule top 171.33, expected
  171.30").

### Outcome

`python -m pytest`: **199 passed, 6 skipped** (schema validation; polars-only tests, polars not
installed).

### Questions

None new.

## Session 9 (2026-12-13): documentation site and 0.1.0

Scheduled run "clinify clean-room: implementation session 9 (docs site, 0.1.0)". Specification tag
`spec-v2`.

### Sources consulted

- This repository: `CLEANROOM.md`, `STATUS.md`, `README.md`, `docs/*.md`, the source in
  `src/clinify/`, `pyproject.toml`, `.github/workflows/ci.yml`, `LICENSE`.
- `clinify-cleanroom-spec` at `spec-v2`: `PROCESS.md` (Implementer role), `spec/01-public-api.md`
  and `spec/02-appearance-api.md` (for the docstrings). Nothing under `reviews/` or `tools/`.
- Tool documentation only, from the installed packages' own behaviour and my knowledge of their
  documented configuration: MkDocs (configuration, `hooks`, `exclude_docs`, `validation`,
  `File.generated`), Material for MkDocs (theme options), mkdocstrings and its Python handler
  (`:::` directives, handler options, Google-style docstrings), pymdown-extensions (snippets,
  superfences), GitHub Actions' `actions/upload-pages-artifact` and `actions/deploy-pages`. No web
  browsing; no other table-formatting or Word-writing library, R package or earlier port consulted.
- PyPI packages installed with pip (all permissive): `mkdocs` 1.6.1 (BSD-2-Clause),
  `mkdocs-material` 9.8.2 (MIT), `mkdocstrings[python]` 1.0.8 (ISC) with `mkdocstrings-python`
  2.0.11 (ISC), `griffelib` 2.4.1 (ISC), `mkdocs-autorefs` 1.4.5 (ISC), `pymdown-extensions`
  13.1.2 (MIT), `ruff` 0.17.7 (MIT, signature formatting) and their dependencies. Already present:
  pandas, numpy, lxml, pypdf, pypdfium2, pytest; LibreOffice and poppler's `pdftoppm` (system).

### Changes

- **Site** (`mkdocs.yml`, Material theme, `site_url` https://atorus-research.github.io/clinify-python/):
  home page `docs/index.md` from the README's opening; nav Home, Getting started, User guide
  (worked examples, appearance, options, caveats, rendered examples), API reference, Changelog
  (`CHANGELOG.md` via snippets), License (Apache-2.0, copyright Atorus Research, full text via
  snippets). `docs/README.md` stays as the GitHub index and is excluded from the site. Internal
  links needed no changes; `mkdocs build --strict` passes with link and anchor validation on.
- **API reference** (`docs/api/`): overview, building tables, `clin_*` modifiers (pagination;
  headers, widths, alignment; spacing; titles and footnotes), documents and writing, looks / house
  styles / options, errors. Every name in `clinify.__all__` has an entry (`options` through
  `clinify.defaults.Options`); `tests/test_docs.py` checks this.
- **Docstrings**: every public function and class now has a Google-style docstring with Args,
  Returns, Raises and, where useful, an example, written from spec 01 and 02 and the user guide.
  Methods without docstrings (`ClinTable.displayed_columns`, `header_depth`, `to_html`, `spec`;
  `ClinDoc.tables`, `to_html`; `PageSetup.from_inches`, `letter`, `a4`; `Options.get`, `set`,
  `using`; `HouseStyle.with_*`; `Look.is_empty`) and `TextBlock`, `PlannedPage`, `UNSET` got one.
  The package docstring now cites `spec-v2`. No code changed.
- **Rendered examples**: three programs in `docs/gallery/` (demographics summary, adverse event
  listing, column sets across pages) with invented data. The MkDocs hook `ci/docs_examples.py`
  runs them in a temporary folder on every build, adds the `.docx` files to the site and, when
  `soffice` and `pdftoppm` are available, a PDF and PNG previews of the first pages; without them
  (or with `CLINIFY_DOCS_PREVIEWS=0`) the page links the documents only and the build still
  passes. A failing example fails the build. Checked both ways here.
- **Deployment**: `.github/workflows/docs.yml` (push to `main`, manual dispatch): installs
  LibreOffice Writer, poppler and Liberation fonts (`continue-on-error`), `pip install -e
  ".[docs]"`, `mkdocs build --strict`, `actions/upload-pages-artifact@v3`,
  `actions/deploy-pages@v4`. New `docs` optional-dependency group in `pyproject.toml`.
- **Release prep**: version 0.1.0 in `pyproject.toml` and `clinify.__version__`; `CHANGELOG.md`;
  `ci.yml` `SPEC_REF: spec-v2`; README documentation section points at the site, the clean-room
  paragraph is in the past tense, "Status: work in progress" replaced by the release note;
  `site/` ignored.

### Observation

LibreOffice clips the group label of a page when `clin_row_height(body=..., rule="exact")` is set
(label rows take the body pitch, 01 §4.8, plus the label's own space above). Seen while making the
gallery previews; Word not checked. The gallery uses the default rule. Recorded in `STATUS.md`.

### Outcome

`python -m pytest`: **250 passed, 6 skipped** (schema validation; polars-only tests, polars not
installed). `mkdocs build --strict`: passes (2-3 s, previews included).

### Questions

None new.
