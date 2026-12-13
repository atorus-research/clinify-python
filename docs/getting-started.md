# Getting started

clinify for Python is a port of the R package clinify into Python, with the same functions and
arguments.

## Installing

clinify needs Python 3.10 or later and nothing outside the standard library. Your data comes from
pandas or polars, so install the one you use:

```
pip install "clinify[pandas]"          # pandas (which brings numpy)
pip install "clinify[polars,numpy]"    # polars, with numpy for faster pagination
pip install "clinify[polars]"          # polars only, no numpy
```

numpy is optional. When it is installed, clinify uses it to find page and group boundaries quickly;
without it the same work is done in plain Python. The documents are identical either way.

## A first listing

```python
import pandas as pd
from clinify import clintable, write_clindoc

# listing/data.csv is the adverse-event data of the `listing` case in the input pack
dat = pd.read_csv("listing/data.csv", dtype=str, keep_default_na=False)

ct = (
    clintable(dat)
    .clin_group_by("USUBJID")              # each subject opens a fresh page under its own label
    .clin_page_by(max_rows=20)             # long subjects continue, twenty rows at a time
    .clin_column_headers(ARM=["Treatment", "Arm"], AETERM=["Adverse Event", "Term"],
                         AESTDTC=["Dates", "Start"], AEENDTC=["Dates", "End"],
                         AESEV="Severity", AESER="Serious", AEOUT="Outcome")
    .clin_col_widths(ARM=.2, AETERM=.25, AESTDTC=.1, AEENDTC=.1, AESEV=.1, AESER=.08, AEOUT=.17)
    .clin_add_titles([("Protocol: CDISCPILOT01", "Page {PAGE} of {NUMPAGES}"), "Listing 16.2.7",
                      "Adverse Events"])
    .clin_add_footnotes([("Source: ADAE", "Run: 2026-12-07")])
)
write_clindoc(ct, "py_listing.docx")
```

`clintable` accepts a pandas `DataFrame`, a polars `DataFrame` (a `LazyFrame` is collected first) or
a numpy structured array. The data frame is not copied or changed.

## How the calls work

Every `clin_*` function takes a table first and returns a **new** table; the one you passed in is
left as it was. Each function is also a method of the same name, so these are the same:

```python
from clinify import clin_page_by

t2 = clin_page_by(t, max_rows=20)
t2 = t.clin_page_by(max_rows=20)
```

A program written for R clinify with `|>` becomes a chain of methods, one call per line, with the
same function and argument names. R's `NULL` and `NA` are Python's `None`; a character vector is a
`str` or a list of `str`.

A few functions **refine** an earlier call instead of replacing it: `clin_header_pad`,
`clin_row_height`, `clin_spanner_rule`, `clin_col_widths`, `clin_part_style` and
`clin_column_style`. An argument you do not name keeps the value an earlier call gave it. All other
functions replace their setting.

Mistakes are reported when you make the call: `ValueError` for a bad value, `TypeError` for a bad
type, `ClinColumnError` (a `KeyError`) for a column name that is not in the data, with the valid
names listed. Every clinify exception is a `ClinifyError`.

## How values are shown

Each value becomes text when the document is written: strings as they are (leading spaces are kept,
which matters for aligned numbers such as `" 7 (79.5%)"`), missing values as empty cells, `True` /
`False` as `TRUE` / `FALSE`, whole numbers as digits, other numbers with up to 15 significant digits
and no trailing `.0`, dates and times in ISO form (`2025-04-02`, `2025-04-02 13:05:00`), and a
categorical value as its label. A `"\n"` inside a string starts a new line in the same cell.

Most clinical outputs are prepared as text (formatted numbers, `n (%)` strings) before they reach
clinify; reading the CSV with `dtype=str, keep_default_na=False` (pandas) or `infer_schema_length=0`
(polars) keeps them exactly as written.

`clintable(x, coerce_character=True)` converts every column to its text at once, so that page and
group breaks compare the text rather than the original values.

## Pagination

clinify decides which rows and columns go on each page before anything is written. The rules are
those of R clinify:

| Call | A new page starts… |
|---|---|
| `clin_page_by("PARAM")` | where the value of `PARAM` changes. The column is not shown. |
| `clin_page_by(max_rows=20)` | after every 20 rows, counted again within each group |
| `clin_group_by("USUBJID")` | where `USUBJID` changes; the value is shown as a label above the column headers. Several columns may be given. |
| `clin_group_by("g", caption_by="c")` | also where `c` changes; its value is printed under the last row of the page |
| `clin_group_by(..., when="notempty")` | at every row where the column holds a value (for data where only the first row of a group is filled) |
| `clin_alt_pages(key_cols=[...], col_groups=[[...], [...]])` | each page of rows is printed once per column group, with the key columns repeated first |

A second `clin_page_by` replaces the first, including a `page_by=` given to `clintable`.
`clin_alt_pages` without `clin_page_by` prints 20 rows a page. Missing values never start a page by
themselves.

`clin_auto_page("grp")` leaves the page breaks to Word, allowing them only where a group of `grp`
starts and repeating the column headers on every page. See [Caveats](caveats.md) for what happens
with a group longer than a page.

`t.pages()` returns the planned pages (row indices, columns, group label and caption of each), which
is a quick way to check a configuration before writing:

```python
for p in ct.pages()[:3]:
    print(int(p.rows[0]), len(p.rows), p.columns, p.label, p.caption)   # first row, number of rows, ...
```

`make_grouped_pagenums(values, rows)` numbers pages for data sorted by group, at most `rows` items
per page within each group; it is useful for building a `page_by` column yourself.

## Column headers

```python
t = t.clin_column_headers(
    row_label1="", row_label2="",
    pbo="Placebo\n(N=86)",
    low=["Xanomeline", "Low Dose\n(N=84)"],
    high=["Xanomeline", "High Dose\n(N=84)"],
)
```

- A string gives one header cell; a list gives several levels, the top one first.
- A column with fewer levels than the deepest one sits in the bottom row, with blank cells above it.
- Identical neighbouring cells in a header row are merged into one spanning cell (here
  "Xanomeline"). `merge=` chooses the rows that merge: `True`/`"all"`, `False`/`"none"`,
  `"spanners"` (all but the bottom row), a list of row numbers counted from the top (`[1]`), a list
  of negative numbers for rows to leave out (`[-3]`), or one `True`/`False` per row.
- Columns whose names are not Python identifiers are given in a mapping first:
  `t.clin_column_headers({"Visit 1": "Week 0"}, AVAL="Value")`.
- Without this call, each column's header is its label (from `clintable(x, labels={...})`, or a
  pandas frame's `df.attrs["labels"]`) or its name. A label containing `"||"` is split into levels:
  `"Dates||Start"`.

`clin_spanner_rule()` draws a rule under each spanning cell of the upper header rows, across exactly
the columns it spans. Even without it, upper header cells that hold text are ruled underneath; calling
it with `border=False` removes those rules, and `border=Rule(0.5)` changes them.

## Column widths and alignment

```python
t = t.clin_col_widths(row_label1=.17, row_label2=.3, pbo=.176, low=.176, high=.176)
t = t.clin_table_align("center")
```

Widths are fractions of the full table width, which is the width between the page margins
(`clin_default_table_width()` returns it in inches). Columns you do not name share what is left
equally, page by page (on alternating column pages, only the columns on that page share it). If the
named widths on a page add up to more than 1, clinify warns and scales them down; if they leave
nothing for unnamed columns on that page, writing the document fails with an error naming those
columns. When the named widths add up to less than 1 and no column is unnamed, the table is narrower
than the page and `clin_table_align` places it.

Tables are left-aligned unless `clin_table_align("center")` or `"right"` is called. Left alignment
keeps the columns of a monospaced table at fixed positions from the margin.

## Row heights and spacing

| Call | Sets |
|---|---|
| `clin_row_height(body=14, rule="exact")` | the height ("pitch") of body rows; also `title=`, `footnote=`, `header=`. `rule="atleast"` (default) lets wrapped text grow a row, `"exact"` fixes the height and clips, `"auto"` ignores the pitch. `unit=` may be `"pt"`, `"in"`, `"cm"` or `"mm"` |
| `clin_row_height(header_leading=0.8)` | the distance between the lines of a multi-line column header, as a proportion of single spacing (1 = single). Between 0 and 10 |
| `clin_header_pad(above=2, below=3, rule_to_body=6)` | space above and below the header text (all header rows, or `rows=[...]`), and between the rule under the header and the first body row |
| `clin_group_pad("row_label1", size=9, when="notempty")` | extra space above each body row that starts a group of `row_label1` (not the first row of a page) |

Lengths are in points unless a `unit` is given.

## Titles, footnotes and the footnote page

```python
t = (t.clin_add_titles([("Protocol: CDISCPILOT01", "Page {PAGE} of {NUMPAGES}"),
                        "Table 14-2.01",
                        "Summary of Demographic and Baseline Characteristics"])
      .clin_add_footnotes([("Source: ADSL", "Program: t_demog.py")])
      .clin_add_footnote_page(["Abbreviations: n = number of subjects", "Footnote page, line 2"]))
```

- Each line is a string, or a pair whose first part is set at the left and second at the right of
  the page.
- A single-part title is centred; footnotes are left-aligned. `align=` takes one value per line, or
  one for all: `"left"`, `"center"`, `"right"` (`"split"` is the only choice for two-part lines).
- `{PAGE}` and `{NUMPAGES}` become Word's page-number fields in titles, footnotes and the footnote
  page, always. In the table body or header they stay as typed.
- `tokens={"STUDY": "HLW-2208"}` replaces `{STUDY}` in the lines.
- Titles and footnotes may also come from a data frame with columns `type` (`title`, `footnote`,
  `footnote_page`), `text1`, and optionally `text2` and `align`: `t.clin_add_titles(spec_df)` takes
  the title rows, `t.clin_add_footnotes(spec_df)` the footnote rows.
- `new_title_footnote([...], sect="titles")` builds a block that can also hold three-part lines
  (left, centre, right), passed as `ft=`.
- The footnote page, if any, is the first page of the document and counts in the page numbers.
- `clin_replace_pagenums(t)` is accepted for programs written after R's pattern; it changes nothing,
  because the page-number fields are always written.

## Documents of several tables

```python
from clinify import clindoc, write_clindoc

doc = (clindoc(t_demog, t_vitals)
       .clin_add_titles(["Study HLW-2208", "Page {PAGE} of {NUMPAGES}"])
       .clin_add_footnotes(["Source: ADSL, ADVS"]))
write_clindoc(doc, "tables.docx")
```

Each table starts on a new page; page numbers run on across the tables. The document has one set of
titles and footnotes; titles and footnotes set on the individual tables are ignored (with a warning).
The document's own titles and footnotes use the library's default row heights, whatever
`clin_row_height` set on the tables. A document of one table (`clindoc(t)`, or passing the table to
`write_clindoc`) keeps that table's titles, footnotes and row heights.

`write_clindoc(x, "out.docx")` writes to a temporary file and moves it into place, so a failed write
leaves no partial file. It also accepts an open binary file (`io.BytesIO()`, for example), which it
writes to and leaves open.

## Previews

In Jupyter, a table or document displays as an HTML preview of its first pages (three by default),
built from the same page plan as the Word document: rows, columns, merged headers, labels, captions,
alignment, emphasis and rules. `t.to_html(pages=[1, 5])` returns the HTML for chosen pages. The
number of pages shown is the option `preview_pages` ([Options](options.md)).
