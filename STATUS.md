# Status

As of session 4 (2026-12-12). Specification: `clinify-cleanroom-spec` tag `spec-v1`.

## Done

| Item | Content | Tests |
|---|---|---|
| M1–M5 (session 1) | table model and adapters; pagination (04) with R parity; public and appearance API (01, 02); grid and streaming DOCX writer (05, 06); HTML preview (07); case programs and runner; performance tests (08) | `test_frames`, `test_pagination_parity`, `test_case_plans`, `test_api`, `test_appearance`, `test_docx`, `test_preview`, `test_performance` |
| S1 | maintainer answers: Q-1/2/3/6/7 confirmed (markers now cite them); **Q-4 numpy optional** (`clinify/_vec.py`, both branches, numpy an extra); **Q-5** document titles use default pitches | `vec_mode` fixture, `test_without_numpy.py`, `test_docx.py::test_clindoc_titles_use_default_pitches` |
| S2 | review notes: description and three messages reworded | — |
| S3 | schema test works on an unmodified Part 4 folder (local `xml:` declaration, offline); all XML parts matched by namespace | `test_schema.py` (loader test always runs; validation skipped without `CLINIFY_OOXML_SCHEMAS`) |
| S4 | geometry fixtures (09 §9.3) and Word-PDF comparison, `examples/geometry.py`, usage in `examples/README.md` | `test_geometry.py` |
| S5 | CI workflow (3.10–3.14, no-numpy job, slow job, licence job); `ci/licence_report.py`; Python 3.11 fix | CI on GitHub |
| S6 | user documentation in `docs/` | snippets run by hand |
| R3 (session 3) | review notes on session 2: first listing uses the `listing` case values; study placeholder `HLW-2208`; `paging.py` comment reworded | all 24 doc snippets run; full suite passes |
| R4 (session 4) | review follow-up: the three worked examples in `docs/examples.md` use the names of 09 §9.1 (`<case>/data.csv`, `dat`/`alt`, `ct`/`ct2`, `py_<case>.docx`) | all 23 doc snippets run; full suite passes |

Run: `python -m pytest` (all) or `python -m pytest -m "not slow"`. Tests find the specification's
`inputs/` at `../clinify-cleanroom-spec` or `$CLINIFY_SPEC_DIR`, and skip those tests otherwise.
Results here: with numpy 182 passed, 1 skipped; without numpy (polars only) 127 passed, 30 skipped.

Timings (10,000 rows / 800 pages; 10,000 pages): 0.19 s / 0.44 s with numpy, 0.19 s / 0.42 s
without (budget 5 s each). Details in `IMPLEMENTER_LOG.md`.

## Next (in order)

1. **Schema validation** (coordinator, locally): extract `OfficeOpenXML-XMLSchema-Transitional.zip`
   unmodified, set `CLINIFY_OOXML_SCHEMAS` (optionally add the Part 2 OPC schema folder, separated
   by `os.pathsep`), run `python -m pytest tests/test_schema.py -s`; the output lists any part that
   had no schema.
2. **Word checks (09 §9.4)** on macOS and Windows Word: `python examples/run_cases.py`; open each
   document (no repair prompt), export to PDF, then
   `python examples/geometry.py compare <case> <pdf>` for each case (see `examples/README.md`).
   Run V1–V6 and record the results here and in `IMPLEMENTER_LOG.md`. Adjust only the calibration
   constants in `src/clinify/defaults.py` (05 §5.9).
3. **CI inputs**: add a read-only token for `atorus-research/clinify-cleanroom-spec` as the
   repository secret `SPEC_REPO_TOKEN`. Without it, CI skips every test that needs the input pack
   (cases, parity fixtures, reference PDFs); the other tests run.

## Known gaps and notes

- Not yet verified in Microsoft Word: everything in 09 §9.4 (V1–V6), including the header/footer
  tables without a trailing paragraph (V4) and `w:keepNext` row keeping (V2).
- Schema validation has not been run in this sandbox (ECMA site blocked); the loader is tested on a
  synthetic schema set only.
- Geometry comparison has been exercised against LibreOffice renderings only (words and rules of
  `demog` and `listing` within 0.5 pt); Word-exported PDFs are still to come.
- The HTML preview of three `listing` pages is about 114 kB, larger than the ~60 kB estimate in
  07 §7.3, because every cell carries inline styles as 07 §7.2 requires.
- The performance tests time with `tracemalloc` running for the memory check, so the 10,000-row
  time printed there (~1 s) is higher than the untraced figure; `CLINIFY_PERF_FACTOR` (default 2)
  scales all budgets, which are asserted only with numpy.
- `docProps/core.xml` carries the current UTC time, so whole packages are not byte-reproducible;
  every other part is.
