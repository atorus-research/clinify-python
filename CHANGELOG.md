# Changelog

## 0.1.0 (2026-12-13)

First public release, under the Apache License, Version 2.0.

- Tables from pandas or polars data frames (or numpy structured arrays) with `clintable`, configured
  with R clinify's functions and arguments as Python functions and chainable methods.
- Pagination by a page variable, a fixed number of rows, groups with labels and captions, column
  sets across pages (`clin_alt_pages`), and Word-driven page breaks between groups
  (`clin_auto_page`).
- Multi-level column headers with merged spanners and spanner rules, column widths, table alignment,
  row heights, header padding and group padding.
- Titles, footnotes and a footnote page, with `{PAGE}` / `{NUMPAGES}` page-number fields and tokens.
- Documents of several tables (`clindoc`) written directly to `.docx` without Word
  (`write_clindoc`).
- Appearance API: `Look`, `Rule`, part, column and row styles, rules by position, and house styles;
  an option registry for page setup and defaults.
- HTML previews in Jupyter.
- numpy, pandas and polars are all optional; the documents written are the same with or without
  numpy.
- Documentation site with a user guide, an API reference and rendered examples.
