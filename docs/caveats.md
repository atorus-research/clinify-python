# Caveats

clinify decides which rows and columns make up each page and writes them to Word. It does not lay
text out itself, so a few things are left to Word or cannot be known in advance.

## Word-driven pages with `clin_auto_page`

`clin_auto_page` lets Word choose the page breaks, but only in front of a row that starts a group, and
repeats the column headers (and the group label, if any) at the top of each page. A group stays in
one piece **only if it fits on one page**. When a group is longer than a page, no arrangement of the
breaks can keep it together, and Word decides where to divide it; a row itself is never split across
two pages.

Two consequences:

- clinify does not know where Word's breaks fall, so the HTML preview of such a table shows it whole,
  with a note and a dashed line before each row where a break is allowed.
- The page total that a viewer shows before Word has laid out the document counts planned pages,
  which is exact only without `clin_auto_page`. Word recomputes `{PAGE}` and `{NUMPAGES}` itself
  when it lays out the document.

`clin_auto_page` can be combined with `clin_page_by`, `clin_group_by` and `clin_alt_pages`: the
explicit pages are cut first, and Word then flows each one, so one planned page may print as several.

## Planned pages that are too long for the paper

With explicit pagination (`clin_page_by`, `clin_group_by`), clinify starts a new page where you
asked, but it does not measure whether the rows of a page fit the paper: that depends on the text, the
row heights and the font. If a planned page is too long, Word continues it on an extra page; the
column headers repeat there. Choose `max_rows` (or row heights with `clin_row_height`) so that a page
fits.

## Row heights and text

- `clin_row_height(rule="exact")` fixes a row's height and **clips** text that does not fit.
  `"atleast"` (the default) lets a row grow.
- `header_leading` below about 0.6 makes the lines of a Courier New header overlap. This is allowed.
- Spacing set with `clin_header_pad`, `clin_group_pad` and `rule_to_body` takes precedence over the
  `space_above`/`space_below` of a `Look` in the same cells.

## Pagination details

- Under `when="change"` (and for `clin_page_by`), two rows are compared only when both hold a
  value; a missing value (`None`, NaN, NaT, a null) never starts a page. So a column that is filled
  on the first row of each block and **missing** below it does not split at all, and one padded with
  **empty strings** `""` splits wherever it changes into or out of `""`. For columns filled only on a
  group's first row, use `when="notempty"`, which starts a group at every row that holds text.
- When every row starts a new group (for example, a caption column that changes on every row) and a
  row limit is set as well, every row is a page of its own. clinify does this rather than stopping
  with an error.
- Column widths that leave nothing for the columns without a width on a page make writing fail, with
  an error naming those columns.

## Titles, footnotes and documents

- `{PAGE}` and `{NUMPAGES}` become page-number fields in titles, footnotes and the footnote page
  only. In the column header and the body they are printed as typed.
- The footnote page is always the first page of a document, and counts in the page numbering.
- In a document of several tables, the tables' own titles and footnotes are ignored (with a warning);
  the document's titles and footnotes use the library's default row heights.

## Appearance

There are no vertical rules, no rules at positions other than those listed in
[Appearance](appearance.md#rules), no merged cells in the body, and one look per cell.

## Files

- The document records the time it was written (in `docProps/core.xml`), so two runs give files that
  differ in that one part; everything else is identical for the same input.
- LibreOffice opens the documents, but lays them out slightly differently from Word: for example, it
  does not add a cell's bottom margin to a row of exact height, and substitutes another monospaced
  font when Courier New is not installed. Word is the reference.
