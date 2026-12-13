# Worked examples

These are the three reference cases the library is checked against. Each was first written as an R
clinify program; the Python versions below follow them call for call, and are also in the test suite
(`tests/cases/__init__.py`). Run `python examples/run_cases.py` to write all three into
`examples/out/`.

The reference documents were produced on A4 landscape paper with 2.5 cm margins and centred tables,
which differ from the library's defaults (US Letter, 1 in margins, left-aligned tables). So each
example calls `clin_table_align("center")`, and the documents are written with this page setup:

```python
import clinify
from clinify import Look, PageSetup, clintable, write_clindoc

CASE_PAGE = PageSetup(
    width=16838, height=11906, orientation="landscape",      # A4 landscape, in twips
    margin_top=1417, margin_bottom=1417, margin_left=1417, margin_right=1417,   # 2.5 cm
    header=705, footer=705,
)

def write_case(x, path):
    with clinify.options.using(docx=CASE_PAGE):
        write_clindoc(x, path)
```

(A twip is 1/20 of a point; 1440 twips make an inch. `PageSetup.a4()` gives A4 landscape with the
default margins, and `PageSetup.from_inches(...)` takes inches.)

## 1. A demographics summary (`demog`)

The data are already formatted as text: two stub columns (`row_label1` holds the characteristic on
the first row of each block, `row_label2` the statistic), one column per treatment group, and a
column `grp` that numbers the blocks.

```
row_label1,row_label2,pbo,low,high,grp
Sex n (%),n,65 (24.2%), 7 (79.5%),69 (10.2%),0
,Female,46 (43.4%),50 (16.7%),38 (73.0%),0
...
```

```python
import pandas as pd

dat = pd.read_csv("demog/data.csv", dtype=str, keep_default_na=False)
centred = Look(align="center")

ct = (
    clintable(dat)
    .clin_auto_page("grp", drop=True)
    .clin_group_pad("row_label1", when="notempty")
    .clin_column_headers(
        row_label1="", row_label2="",
        pbo="Placebo\n(N=86)",
        low=["Xanomeline", "Low Dose\n(N=84)"],
        high=["Xanomeline", "High Dose\n(N=84)"],
    )
    .clin_col_widths(row_label1=.17, row_label2=.3, pbo=.176, low=.176, high=.176)
    .clin_spanner_rule()
    .clin_header_pad(rule_to_body=6)
    .clin_add_titles([("Protocol: CDISCPILOT01", "Page {PAGE} of {NUMPAGES}"),
                      "Table 14-2.01",
                      "Summary of Demographic and Baseline Characteristics"])
    .clin_add_footnotes([("Source: ADSL", "Program: t_demog.R")])
    .clin_part_style(header=centred)
    .clin_column_style(pbo=centred, low=centred, high=centred)
    .clin_table_align("center")
)
write_case(ct, "py_demog.docx")
```

What each step does:

- `clin_auto_page("grp", drop=True)` lets Word place the page breaks, only between blocks, so a
  characteristic is never split from its statistics; `grp` itself is hidden. All 17 rows fit on one
  page here.
- `clin_group_pad("row_label1", when="notempty")` adds space above each row that starts a new
  characteristic (where `row_label1` holds text): exactly `size` (9 pt by default), as Word adds
  it, so these rows sit about 5 pt higher than in R clinify's output. The first row under the header
  takes `rule_to_body` instead.
- The header has two levels. "Xanomeline" is given for both active arms, so the two cells merge into
  one spanning cell, and `clin_spanner_rule()` rules it across the two columns. "Placebo" has one
  level and sits in the bottom row; `"\n"` breaks a label onto a second line.
- The widths add up to 0.998 of the page width, so the table is very slightly narrower than the
  space between the margins, and centred.
- `clin_header_pad(rule_to_body=6)` puts 6 pt between the rule under the header and the first row.
- The last two style calls centre every header cell and the body of the three treatment columns
  (see [Appearance](appearance.md)). The stub columns stay left-aligned.

Result: one page; the title's first line has the protocol at the left and "Page 1 of 1" at the
right.

## 2. Column sets across pages (`alt`)

Forty rows of a listing with more columns than one page holds comfortably: key columns `id` and
`name`, data columns `a`–`e`, a group column `grp` and a caption column `cap`.

```python
alt = pd.read_csv("alt/data.csv", dtype=str, keep_default_na=False)   # ids stay "000", "001", ...

ct2 = (
    clintable(alt)
    .clin_page_by(max_rows=12)
    .clin_group_by("grp", caption_by="cap")
    .clin_alt_pages(key_cols=["id", "name"], col_groups=[["a", "b", "c"], ["d", "e"]])
    .clin_col_widths(id=.1, name=.2)
    .clin_row_height(body=14, rule="exact")
    .clin_add_titles([("Alt pages", "Page {PAGE} of {NUMPAGES}"), "Listing with groups and captions"])
    .clin_add_footnotes(["A footnote"])
    .clin_add_footnote_page(["Footnote page line 1", ("Left", "Right")])
    .clin_table_align("center")
)
write_case(ct2, "py_alt.docx")
```

- Rows are cut into pages of at most 12, starting afresh wherever `grp` or `cap` changes. With
  groups of 15 and 25 rows (the caption changes with the group), the row pages are rows 1–12,
  13–15, 16–27, 28–39 and 40.
- Each row page is printed twice: once with `id`, `name`, `a`, `b`, `c`, then with `id`, `name`,
  `d`, `e`. That makes 10 table pages.
- Each page has the group value as a label above the header and the caption value under its last
  row.
- `id` and `name` take 10 % and 20 % of the width; the other columns on each page share the rest
  equally (`a`, `b`, `c` a third each of 70 % on one page; `d` and `e` half each on the next).
- Every body row is exactly 14 pt tall.
- The footnote page comes first, so the document has 11 pages and the footnote page is page 1
  of 11.

## 3. An adverse event listing (`listing`)

500 adverse events for 20 subjects, 25 events each, over 40 pages.

```python
dat = pd.read_csv("listing/data.csv", dtype=str, keep_default_na=False)

ct = (
    clintable(dat)
    .clin_group_by("USUBJID")
    .clin_page_by(max_rows=20)
    .clin_column_headers(ARM=["Treatment", "Arm"], AETERM=["Adverse Event", "Term"],
                         AESTDTC=["Dates", "Start"], AEENDTC=["Dates", "End"],
                         AESEV="Severity", AESER="Serious", AEOUT="Outcome")
    .clin_col_widths(ARM=.2, AETERM=.25, AESTDTC=.1, AEENDTC=.1, AESEV=.1, AESER=.08, AEOUT=.17)
    .clin_add_titles([("Protocol: CDISCPILOT01", "Page {PAGE} of {NUMPAGES}"), "Listing 16.2.7",
                      "Adverse Events"])
    .clin_add_footnotes([("Source: ADAE", "Run: 2026-12-07")])
    .clin_table_align("center")
)
write_case(ct, "py_listing.docx")
```

- Each subject starts a new page with the subject's ID as the group label; with at most 20 rows a
  page, each subject's 25 events take two pages (20 + 5): 40 pages in all.
- The header has two levels. "Dates" spans Start and End; "Treatment" over "Arm" and "Adverse Event"
  over "Term" are single cells. The upper cells that hold text are ruled underneath by default.
  Severity, Serious and Outcome have one level and sit in the bottom row.
- The widths add up to 1, so the table fills the space between the margins.

The same program with a polars frame gives the same document (only the creation time stored in the
file differs):

```python
import polars as pl
dat = pl.read_csv("listing/data.csv", infer_schema_length=0)   # every column as text
```
