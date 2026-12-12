# Status

As of session 1 (2026-12-12). Specification: `clinify-cleanroom-spec` tag `spec-v1`.

## Done

| Milestone | Content | Tests |
|---|---|---|
| M1 | `pyproject.toml` (src layout, package `clinify`, pytest config); table model (`TableSpec` and sub-specs, immutable `ClinTable`/`ClinDoc`); pandas, polars and numpy adapters; value-to-text table of 01 §2.1 | `test_frames.py` |
| M2 | Pagination engine (04): all 13 non-error scenarios of `r_pagination.json` reproduced exactly; `r2_max`/`r3_max` page one row each (Q1); case plans 1 / 10 / 40 | `test_pagination_parity.py`, `test_case_plans.py` |
| M3 | All functions of 01 and 02: `clin_*`, titles/footnotes (lists, data-frame specs, tokens, `ft`), `clindoc`, options registry with `using`, `PageSetup`, `Look`/`Rule`/`HouseStyle`, part/column/row styles, rules by position, house style | `test_api.py`, `test_appearance.py` |
| M4 | Grid building (03 §3.5, 05) and streaming DOCX writer (06): fixed parts, `document.xml` streamed through `ZipFile.open(..., force_zip64=True)`, atomic writes, page-number fields, footnote page first, header/footer title tables, calibration constants in `defaults.py` | `test_docx.py` (09 §9.2 structure items, polars byte-identical, Q20 page numbers, multi-table) |
| M5 | Case programs (`tests/cases/`), `examples/run_cases.py` writing into `examples/out/` (page counts 1, 11, 40; also checked through LibreOffice when present), HTML preview (07), performance tests (08) | `test_preview.py`, `test_performance.py` (marked `slow`) |

Run: `python -m pytest` (all) or `python -m pytest -m "not slow"`. Tests find the specification's
`inputs/` at `../clinify-cleanroom-spec` or `$CLINIFY_SPEC_DIR`, and skip those tests otherwise.

Measured on this sandbox: 10,000-row listing (800 pages) 0.24 s; 10,000 pages 0.56 s; peak traced
memory 4.6 MB.

Indicative geometry: with LibreOffice rendering, every word of `demog` and `listing` pages 1–2 is
within 0.5 pt of the reference PDF. `alt` differs because LibreOffice does not add the bottom cell
margin to exact-height rows as Word does ([MS-OI29500] 2.1.180 d, which spec 05 §5.5.3 relies on), so
it is not a measure of Word output.

## Next (in order)

1. **Word checks (09 §9.4)** need Microsoft Word on macOS and Windows: open the three documents in
   `examples/out/` (no repair prompt), export to PDF, compare with the reference PDFs; run
   verification items V1–V6 and record results here and in `IMPLEMENTER_LOG.md`. Adjust only the
   calibration constants in `src/clinify/defaults.py` (05 §5.9).
2. **Schema validation**: obtain ECMA-376 Part 4 `OfficeOpenXML-XMLSchema-Transitional.zip` (the
   sandbox could not reach ecma-international.org), extract it, set `CLINIFY_OOXML_SCHEMAS`, and run
   `tests/test_schema.py`; fix any ordering or attribute errors it reports.
3. **Geometry fixtures (09 §9.3)**: a helper that extracts words and rule rectangles from the case
   PDFs into `tests/fixtures/geometry/*.json`, and a comparison for Word-exported PDFs.
4. CI workflow (tests on every commit, `slow` separately) and a dependency-licence report (09 §9.6).
5. User documentation, including the `clin_auto_page` caveat of 06 §6.7 (a group longer than a page
   is divided where Word decides).
6. Answers to Q-1…Q-7 (`QUESTIONS.md`): update the code at each `# Q-n` marker.

## Known gaps and notes

- Not yet verified in Microsoft Word: everything in 09 §9.4 (V1–V6), including the header/footer
  tables without a trailing paragraph (V4) and `w:keepNext` row keeping (V2).
- The HTML preview of three `listing` pages is about 114 kB, larger than the ~60 kB estimate in
  07 §7.3, because every cell carries inline styles as 07 §7.2 requires.
- The linearity test (`test_performance.py::test_linearity`) compares per-page times and can be
  noisy on a busy machine; `CLINIFY_PERF_FACTOR` (default 2) scales all budgets.
- `docProps/core.xml` carries the current UTC time, so whole packages are not byte-reproducible;
  `document.xml` and the other parts are.
