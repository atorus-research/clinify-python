# API reference

Everything below is importable from the top-level package (`from clinify import ...`). The pages
are generated from the library's docstrings.

Every `clin_*` function that takes a table as its first argument is also a method of
[`ClinTable`][clinify.ClinTable] with the same name and arguments (without `x`), so
`clin_page_by(t, max_rows=20)` and `t.clin_page_by(max_rows=20)` are the same call. The title,
footnote, part-style, rule and house-style functions are methods of [`ClinDoc`][clinify.ClinDoc]
too, and both classes have a `write_clindoc(file)` method.

| Page | Contents |
|---|---|
| [Building tables](tables.md) | `clintable`, `ClinTable`, the page plan, `make_grouped_pagenums`, `clin_default_table_width` |
| [clin_* modifiers](modifiers.md) | pagination, column headers and widths, spacing, titles and footnotes |
| [Documents and writing](documents.md) | `ClinDoc`, `clindoc`, `as_clindoc`, `write_clindoc` |
| [Looks, house styles and options](appearance.md) | `Look`, `Rule`, `HouseStyle`, the style functions, `clinify.options`, `PageSetup` and the surface defaults |
| [Errors](errors.md) | `ClinifyError`, `ClinColumnError`, `ClinPaginationError` |

Lengths are in points unless an argument says otherwise; column widths are fractions of the table
width; page setup lengths are in twips (1/20 pt).
