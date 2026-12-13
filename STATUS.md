# Status

As of session 7 (2026-12-13). Specification: `clinify-cleanroom-spec` tag `spec-v2` (revision 4).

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
| W1 (session 5) | Word check of 2026-12-12: extra last page fixed (`w:sectPr` now the last child of `w:body`, ECMA-376 §17.6.17; Q-8 asks to correct 06 §6.2); rule positions raised as Q-9 (needs markup that 06 §6.6 does not allow; writer unchanged) | `test_docx.py::test_single_final_section` |
| W2 (session 5) | `examples/word_checks.py`: V2-V6 documents (+ R1 diagnostic for Q-9), generated README, `measure` subcommand | `test_word_checks.py` |
| Q9 (session 6) | rules with a row beneath are written on both sides (bottom of the upper cells, identical top of the cells beneath); chosen from R1 and the run 2 offsets, which a border model explains word by word; predicted: every word and rule of the three cases within 0.27 pt of the reference in Word | `test_docx.py::test_listing_rules`, `test_between_row_rules_on_both_sides`, `test_carry_rules_partial_cover`; `test_word_checks.py::test_rule_sides_round_trip` |
| G1 (session 6) | `geometry.py compare` compares the positions of all shared words even when a page's words differ; differing words listed separately | `test_geometry.py::test_positions_compared_when_words_differ`, `test_nearest_pairs_for_repeated_text` |
| V2S (session 7) | spec-v2: Q21/Q22 checked against 06 §6.2, §6.6, 03 §3.5.1, 05 §5.5.5, 09 §9.2; fixed: one rule per caption boundary (`above_caption` on both sides, wins over `end_of_body`); rule copies now in the grid model (`PageGrid.rows`) | `test_docx.py::test_one_rule_per_caption_boundary`, `test_outer_edge_rules_one_side`; `test_appearance.py::test_grid_rows_carry_rules_below_to_cells_beneath` |
| Q10 (session 7) | Q-10 / Q23: `GROUP_PAD_BASE` removed; a padded row gets exactly `size` (`demog`: 180 twips) | `test_docx.py::test_demog_rows`, `test_appearance.py::test_spacing_functions_override_looks` |
| G2 (session 7) | `geometry.py compare`: padded-row allowance of 09 §9.4 step 2 (reference − 5k pt, ±(tol + 0.2k)); header/footer and k = 0 unchanged; `--no-pad-allowance` | `test_geometry.py::test_pad_allowance_*`, `test_padded_*`, `test_command_line` |
| W3 (session 7) | `word_checks.py`: V6 now one document (`v6_demog`, checks 9 pt); **V7** `v7_bottom_edge` + `measure` | `test_word_checks.py::test_v6_padding_exactly_size`, `test_measure_v6`, `test_v7_markup`, `test_measure_v7` |
| R4 (session 4) | review follow-up: the three worked examples in `docs/examples.md` use the names of 09 §9.1 (`<case>/data.csv`, `dat`/`alt`, `ct`/`ct2`, `py_<case>.docx`) | all 23 doc snippets run; full suite passes |

Run: `python -m pytest` (all) or `python -m pytest -m "not slow"`. Tests find the specification's
`inputs/` at `../clinify-cleanroom-spec` or `$CLINIFY_SPEC_DIR`, and skip those tests otherwise.
Results here (session 7, polars not installed): 198 passed, 6 skipped. Session 4, with polars: 182
passed, 1 skipped; without numpy (polars only) 127 passed, 30 skipped.

Timings (10,000 rows / 800 pages; 10,000 pages): 0.19 s / 0.44 s with numpy, 0.19 s / 0.42 s
without (budget 5 s each). Details in `IMPLEMENTER_LOG.md`.

## Next (in order)

1. **Word checks, round 4** (coordinator, Word on macOS and Windows):
   - `python examples/run_cases.py`, open each case document, export to PDF,
     `python examples/geometry.py compare <case> <pdf>`. Expected: pass. `demog` is now compared with
     the padded-row allowance (09 §9.4 step 2): its groups 2-4 and everything below them in the
     body table should sit 5, 10 and 15 pt higher than the reference (Q23), and the tool expects that;
     `alt` and `listing` are unchanged from run 3.
   - `python examples/word_checks.py write`, then:
     - **`v7_bottom_edge`** (new, V7): export to PDF, `measure v7_bottom_edge <pdf>`. It reports, for
       `under_titles` and for `end_of_body` on an auto-height and an exact-height (14 pt) table, how
       far each rule's top is from the bottom of the last row. If a rule is higher (LibreOffice draws
       the exact-height one 1 pt inside the row), record the offset; it then goes to `QUESTIONS.md`.
     - `v6_demog`: `measure` should pass (each padded row 9 pt).
     - V2-V5 and the R1 variants as before (optional: nothing in them changed).
   - Still open from earlier rounds: Word on Windows.
   - Record results in `word-check/`. Adjust only the calibration constants in
     `src/clinify/defaults.py` (05 §5.9).
2. **Schema validation** (coordinator, locally): extract `OfficeOpenXML-XMLSchema-Transitional.zip`
   unmodified, set `CLINIFY_OOXML_SCHEMAS` (optionally add the Part 2 OPC schema folder, separated
   by `os.pathsep`), run `python -m pytest tests/test_schema.py -s`; the output lists any part that
   had no schema.
3. **CI inputs**: add a read-only token for `atorus-research/clinify-cleanroom-spec` as the
   repository secret `SPEC_REPO_TOKEN`. Without it, CI skips every test that needs the input pack
   (cases, parity fixtures, reference PDFs); the other tests run.

## Known gaps and notes

- Microsoft Word (Mac 16.115.3, runs 1-3, 2026-12-12/13, `word-check/`): run 3 (session 6 markup)
  passed `geometry.py compare` for all three cases and every `measure`. Since then (session 7) only
  `demog`'s padded rows changed (exactly `size`, Q23) and the caption-boundary rule (no case has
  both a caption and `above_caption`). V7 not yet run. Windows Word not yet run.
- Schema validation has not been run in this sandbox (ECMA site blocked); the loader is tested on a
  synthetic schema set only.
- Geometry comparison has been run on Word-exported PDFs once (2026-12-12, see above) and on
  LibreOffice renderings.
- The HTML preview of three `listing` pages is about 114 kB, larger than the ~60 kB estimate in
  07 §7.3, because every cell carries inline styles as 07 §7.2 requires.
- The performance tests time with `tracemalloc` running for the memory check, so the 10,000-row
  time printed there (~1 s) is higher than the untraced figure; `CLINIFY_PERF_FACTOR` (default 2)
  scales all budgets, which are asserted only with numpy.
- `docProps/core.xml` carries the current UTC time, so whole packages are not byte-reproducible;
  every other part is.
