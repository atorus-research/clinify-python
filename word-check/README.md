# Microsoft Word check, 2026-12-12

Facts recorded by the coordinator. The implementer cannot run Word, so the coordinator ran it and
reports what it measured. No interpretation or suggested fix is given here.

## Environment

- Microsoft Word for Mac 16.115.3 (macOS). PDFs exported with Word's own "Save As PDF".
- Documents: `examples/run_cases.py` at commit `695aa6d`. Every part except `docProps/core.xml`
  (timestamps) is byte-identical to the documents that were opened in Word.
- Comparison: `python examples/geometry.py compare <case> <pdf>` at `695aa6d`, default tolerance
  0.5 pt. The full reports are in `2026-12-12/<case>.txt` and `.json`.

## V1 (09 §9.4)

A new blank document created in Word, switched to landscape and saved, has this section:

```xml
<w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/>
<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>
```

This matches the values the spec expects.

## The three cases

| Case | Pages in Word | Reference pages | Word page sizes (pt) |
|---|---|---|---|
| demog | 2 | 1 | page 1: 842 × 595.25; page 2: 612 × 792 |
| alt | 12 | 11 | pages 1–11: 842 × 595.25; page 12: 612 × 792 |
| listing | 41 | 40 | pages 1–40: 842 × 595.25; page 41: 612 × 792 |

1. **An extra last page in every case.** The last page in Word is portrait US Letter (612 × 792 pt).
   It shows only the page header (titles) and page footer, cut off at the right edge, and no
   table body. LibreOffice does not show this page. Because of it, every "Page x of N" shows N one
   higher than the reference. That is the cause of every "words missing / not in the reference"
   line in the reports.
2. **Horizontal rules drawn higher than in the reference.** (**Correction, run 2 below:** the
   statement first written here, that every word is within 0.5 pt, was wrong. `geometry.py compare`
   checks word positions only on a page whose words match the reference exactly, and the wrong
   page total in "Page x of N" stopped that check on every page.) The rule differences:
   - demog and alt: the `#666666` rule at the reference top 131.55 (demog) or 131.80 (alt) is drawn
     0.75–1.00 pt higher in Word, on every page.
   - listing: the `#000000` rule at the reference top 120.30 is drawn 1.00 pt higher, and the
     `#666666` rule at the reference top 145.55 is drawn 2.00 pt higher, on every page.

V2–V6 have not been run yet. They need test documents (09 §9.4) that the coordinator can open in
Word.

# Microsoft Word check, run 2 (2026-12-12, after session 5)

Same Word version and method. Documents: `examples/run_cases.py` and `examples/word_checks.py write`
at commit `b5dbe96`. Reports: `2026-12-12-run2/<name>.txt`.

## Correction to run 1

The word positions in Word's output of the three cases are identical in run 1 and run 2 (checked
word by word with `pdftotext -bbox`). Run 1 reported no word-position differences only because of
the extra page (see the correction above). The real word differences are listed under "The three
cases" below.

## The three cases

- Page counts now match the reference (1, 11, 40). No page has extra or missing words.
- The rule differences are unchanged from run 1.
- Word positions: every difference is vertical, with Word placing the text higher than the
  reference (horizontal differences are at most 0.25 pt). Count of words by offset (dx, dy) in pt:

| Case | Offsets (count) |
|---|---|
| demog | (0, −1.75) 84; (0, −2.00) 52; (0, −1.00) 8; (0, −2.25) 7 |
| alt | (0, −1.00) 310; (−0.25, −1.00) 175; (0, −0.75) 10; (−0.25, −0.75) 10 |
| listing | (0, −2.25) 2390; (0, −2.00) 2389; (0, −1.00) 160; about 250 more between −1.99 and −2.27 |

  Words that are not listed in the reports (titles, for example) are within 0.5 pt.

## V2–V6 and R1

- `measure` reports PASS for `v2_auto_page` (14 pages), `v3_header_leading`, `v4_header_footer`,
  `v5_rule_widths` (16 pages), `v6_demog_base0`, `v6_demog_base5` and the three `r1_rule_*`
  variants. See the reports for the values.
- V4 by hand: Word showed no repair prompt for any of the twelve documents. The header and footer
  editing view was not inspected.
- V6: only the `measure` output is recorded. The by-hand investigation in Word's table, cell and
  paragraph settings (09 §9.4 V6) has not been done.
- R1 (the rule-markup variants), from the reports:

| Variant | Label rule top | Under-spanner rule top | Under-header rule top | Text below the under-spanner rule |
|---|---|---|---|---|
| A, bottom of upper row (current) | 96.30 | 120.55 | 144.55 | 3.75 below the rule |
| B, top of lower row | 96.30 | 121.55 | 146.55 | 4.75 below the rule |
| C, both | 96.30 | 121.55 | 146.55 | 4.75 below the rule |

# Microsoft Word check, run 3 (2026-12-13, after session 6)

Same Word version and method. Documents: `examples/run_cases.py` and `examples/word_checks.py write`
at commit `54c46e5`. Comparison with `geometry.py` at `54c46e5`, which now checks the positions of
shared words even when a page's words differ. Reports: `2026-12-13-run3/<name>.txt`.

- `geometry.py compare`: **PASS** for demog (1 page), alt (11 pages) and listing (40 pages). With
  `--tolerance 0.3` all three still pass. With `--tolerance 0.1` they do not (98, 236 and 2,523
  report lines).
- Check of the tool: run on the run 1 Word PDF of demog, it now reports 151 word-position
  differences.
- `measure`: PASS for V2, V3, V4, V5, V6 (both documents) and the three R1 variants.
- No repair prompt in Word for any of the twelve documents.
- Still not done: the V4 by-hand look at the header and footer editing view; the V6 by-hand
  investigation; Word on Windows.

## V4 and V6 by hand (2026-12-13)

Done through Word's scripting interface (AppleScript), which reads the same settings that Word's
dialogs show. Documents as in run 3.

**V4** (`v4_header_footer.docx`). In Word's model, the page header story ends at character 70 and
its table ends at character 70. The page footer story ends at 22, and its table ends at 22. Word
added no paragraph after either table, and showed no repair prompt.

**V6** (`v6_demog_base0.docx`, `GROUP_PAD_BASE` = 0). The settings Word reports for the first cell
of each row:

| Row | Cell top padding | Cell bottom padding | Row height rule | Paragraph space before / after | Line spacing |
|---|---|---|---|---|---|
| 3, "Sex n (%)" | 6.0 | 0 | auto | 0 / 0.2 | single |
| 6, "Age (Years)" | 9.0 | 0 | auto | 0 / 0.2 | single |
| 10, "Race n (%)" | 9.0 | 0 | auto | 0 / 0.2 | single |
| 14, "Height at Baseline" | 9.0 | 0 | auto | 0 / 0.2 | single |

Measured in Word's PDF (run 3 `measure`): padded rows take 8.75–9.00 pt more than the unpadded
line pitch in `v6_demog_base0`, and 13.75–14.00 pt more in `v6_demog_base5`. Word therefore adds
exactly the requested top padding and nothing more. No table, row, cell or paragraph setting in
these documents adds space above the text. The ~5 pt by which the reference exceeds `size` is not
something Word adds to this markup. Whatever produces it is in how the reference document was
written. This question goes to the R clinify maintainer.

## V6, Word on its own (2026-12-13)

Run without clinify, to see what Word itself does with top padding. Word built the table: a new
blank document, a 12-row, 2-column table made through Word's scripting interface
(`2026-12-13-v6-native/build_table.applescript`). All text was Courier New 9 pt, single spacing,
space before and after 0. Four rows were then given one setting each, through Word's own
properties:

- row 3: cell top padding 9 pt;
- row 5: paragraph space before 9 pt;
- row 7: paragraph space before "auto";
- row 9: cell top padding 9 pt and paragraph space before 9 pt.

The document was saved by Word and exported to PDF by Word. Copies were made with the compatibility
mode set to 11, 12, 14 and 15, and with no compatibility settings at all. Text tops were measured
with `pdftotext -bbox` (`2026-12-13-v6-native/measure.py`; output in `results.txt`).

| Setting | Space added above the row, compared with an unpadded row (pt) |
|---|---|
| Cell top padding 9 | 8.75 |
| Space before 9 | 9.00 |
| Space before "auto" | 0 (−0.25) |
| Both of the above | 18.03 |

The unpadded line pitch was 10.25 pt. The results were the same in every compatibility mode.
Word adds exactly the requested amount, whether padding is set on the cell or on the paragraph, and
adds nothing of its own. In Word's own behaviour, a row padded by `size` sits `size` lower.

# Microsoft Word check, run 4 (2026-12-13, after session 7)

Same Word version and method. Documents: `examples/run_cases.py` and `examples/word_checks.py write`
at commit `1b8d015`. Comparison and measurement with the tools at `1b8d015`. Reports:
`2026-12-13-run4/<name>.txt`.

- `geometry.py compare` (padded-row allowance of 09 §9.4 step 2 applied by default): **PASS** for
  demog (1 page), alt (11 pages) and listing (40 pages). With `--tolerance 0.3` all three still
  pass. With `--tolerance 0.1` they do not (demog 15, alt 236, listing 2,523 report lines).
- With `--no-pad-allowance`: alt and listing pass; demog fails (120 report lines), as expected now
  that padded rows sit higher than in the reference.
- `measure`: PASS for V2, V3, V4, V5, V6 and the three R1 variants.
  - V6 (`v6_demog`): the three padded rows take 8.75, 9.00 and 8.75 pt more than the unpadded line
    pitch (expected 9.00 ± 0.5).
- `measure`: **FAIL** for V7 (`v7_bottom_edge`).
  - Table 1 (auto row heights): the rule on the table's bottom edge has its top at 154.33; the last
    row's line top plus the row pitch gives 154.30.
  - Table 2 (exact 14 pt rows, row pitch measured 14.00): the rule has its top at 171.33. The
    layout (under-header rule bottom 102.30 + 5 × 14) gives 172.30, a difference of −0.97 pt. The
    last row's line top plus the pitch gives 173.08, a difference of −1.75 pt.
  - The rules under the titles on both pages: top at 66.53, expected 66.41.
  - All rules are 1.00 pt thick, #000000.
  - The rule on table 2's bottom edge is therefore about 1 pt (its own thickness) higher than the
    row boundary. LibreOffice showed the same 1.00 pt in session 7.
- No repair prompt in Word for any of the twelve documents.
