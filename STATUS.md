# Status

As of session 9 (2026-12-13). Version **0.1.0**. Specification: `clinify-cleanroom-spec` tag `spec-v2` (revision 4).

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
| Q11 (session 8) | Q-11 / Q24: V7 closed. Writer unchanged; `measure v7_bottom_edge` expects a bottom-edge rule on exact-height rows one rule thickness above the row boundary (auto rows: at the boundary), says which expectation applied and cites Q-11; run 4 values now PASS (171.33 vs 171.30) | `test_word_checks.py::test_measure_v7`, `test_measure_v7_word_run4` |
| D1 (session 9) | documentation site: MkDocs + Material (`mkdocs.yml`), home page, user guide, API reference from docstrings (mkdocstrings), rendered examples (`docs/gallery/`, run by the hook `ci/docs_examples.py`; LibreOffice previews when available), changelog and licence pages; public docstrings written out (Args/Returns/Raises) from spec 01/02, behaviour unchanged; `.github/workflows/docs.yml` deploys to GitHub Pages; `docs` extra | `test_docs.py` (every `__all__` name in `docs/api/`, docstrings present, gallery scripts run); `mkdocs build --strict` |
| V1 (session 9) | release prep: version 0.1.0 (`pyproject.toml`, `__version__`), `CHANGELOG.md`, CI `SPEC_REF` → `spec-v2`, README documentation and clean-room text | full suite passes |
| R4 (session 4) | review follow-up: the three worked examples in `docs/examples.md` use the names of 09 §9.1 (`<case>/data.csv`, `dat`/`alt`, `ct`/`ct2`, `py_<case>.docx`) | all 23 doc snippets run; full suite passes |

Run: `python -m pytest` (all) or `python -m pytest -m "not slow"`. Tests find the specification's
`inputs/` at `../clinify-cleanroom-spec` or `$CLINIFY_SPEC_DIR`, and skip those tests otherwise.
Results here (session 9, polars not installed): 250 passed, 6 skipped. Session 4, with polars: 182
passed, 1 skipped; without numpy (polars only) 127 passed, 30 skipped.

Timings (10,000 rows / 800 pages; 10,000 pages): 0.19 s / 0.44 s with numpy, 0.19 s / 0.42 s
without (budget 5 s each). Details in `IMPLEMENTER_LOG.md`.

## Next (in order)

1. **Word on Windows** (coordinator): the round 4 checks (cases with `geometry.py compare`,
   `word_checks.py write` + `measure` for V2-V7) have passed on Word for Mac (run 4; V7 closed by
   Q-11). Still open: the same on Windows Word. Record results in `word-check/`; adjust only the
   calibration constants in `src/clinify/defaults.py` (05 §5.9).
2. **Schema validation** (coordinator, locally): extract `OfficeOpenXML-XMLSchema-Transitional.zip`
   unmodified, set `CLINIFY_OOXML_SCHEMAS` (optionally add the Part 2 OPC schema folder, separated
   by `os.pathsep`), run `python -m pytest tests/test_schema.py -s`; the output lists any part that
   had no schema.
3. **GitHub Pages** (repository owner): Settings › Pages › Build and deployment › Source: **GitHub
   Actions**; then push to `main` or run the *Docs* workflow by hand. The site is
   https://atorus-research.github.io/clinify-python/ (Pages on a private repository needs a paid
   plan; on a public one it is free).
4. **CI inputs**: add a read-only token for `atorus-research/clinify-cleanroom-spec` as the
   repository secret `SPEC_REPO_TOKEN`. Without it, CI skips every test that needs the input pack
   (cases, parity fixtures, reference PDFs); the other tests run.

## Known gaps and notes

- Docs site: built here with `mkdocs build --strict` (MkDocs 1.6.1, Material 9.8.2, mkdocstrings
  1.0.8 / python handler 2.0.11); the Pages deployment itself has not run yet (needs the setting
  above). Previews on "Rendered examples" are LibreOffice renderings, not Word. In LibreOffice a
  group label row is clipped when `clin_row_height(rule="exact")` is set (the body pitch also
  applies to label rows); the gallery example therefore uses the default `"atleast"` rule. Not
  checked in Word.

- Microsoft Word (Mac 16.115.3, runs 1-3, 2026-12-12/13, `word-check/`): run 3 (session 6 markup)
  passed `geometry.py compare` for all three cases and every `measure`. Run 4 (session 7 markup):
  all pass except V7, which Q-11 / Q24 closed: on exact-height rows Word draws the bottom-edge rule
  about its thickness (1 pt) above the row boundary, and the writer leaves it there; `measure` now
  expects that (session 8). Windows Word not yet run.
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
