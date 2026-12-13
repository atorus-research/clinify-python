# Appearance

clinify's default appearance is plain: Courier New 9 pt in black throughout, titles centred,
footnotes and table text left-aligned, column headers aligned to the bottom of their cells, body text
vertically centred, 5 pt inner margins at the left and right of each cell, and a few horizontal rules
(listed under [Rules](#rules)). The appearance functions change this in the order a table shell is
usually specified: whole **parts** of the output first, then **columns**, then **rows** chosen by a
variable in the data, and finally the **rules** by position.

## Looks

A `Look` bundles text and cell formatting. Every field is optional; a field left as `None` is taken
from the level below (see [Which instruction wins](#which-instruction-wins)).

```python
from clinify import Look

Look(font="Arial", size=8)                 # size in points, a multiple of 0.5
Look(bold=True, italic=False, underline=True)
Look(color="#1F3864", fill="#F2F2F2")      # text colour, cell background (six hex digits)
Look(align="center", valign="top")         # left / center / right / justify; top / middle / bottom
Look(indent=9)                             # left indent of the text inside the cell, points
Look(space_above=2, space_below=2, space_left=5, space_right=5)   # cell inner margins, points
Look(wrap=False)                           # keep the text on one line
```

Invalid values (a size that is not a multiple of 0.5, a colour that is not six hex digits, a negative
space) raise `ValueError` when the `Look` is created. `a.merged_over(b)` gives a look with `a`'s set
fields over `b`'s.

## Parts

| Part | Cells | Keyed by |
|---|---|---|
| `table` | every cell of the table: header, body, group label, caption | — |
| `header` | column header cells | header level, 1 = top |
| `body` | data rows | — |
| `group_label` | the group label row | — |
| `caption` | the caption row | — |
| `titles` | title lines | line number, 1 = first |
| `footnotes` | footnote lines | line number, 1 = first |
| `footnote_page` | lines of the footnote page | line number, 1 = first |

```python
t = t.clin_part_style(header=Look(align="center"))             # every header cell centred
t = t.clin_part_style(header={1: Look(bold=True)})             # only the top header level bold
t = t.clin_part_style(footnotes={2: Look(italic=True)})        # the second footnote line
t = t.clin_part_style(table=Look(size=8), titles=Look(size=10))
```

A plain `Look` applies to the whole part; a mapping applies to levels or lines, over the part's own
look. A second call refines the first, field by field; `reset=True` replaces the named parts instead
(`clin_part_style(t, body=Look(), reset=True)` clears the body's style). A level or line number that
does not exist when the document is written is ignored with a warning.

A `ClinDoc` takes `clin_part_style` for `titles`, `footnotes` and `footnote_page` only.

## Columns

```python
t = t.clin_column_style(pbo=Look(align="center"), low=Look(align="center"))
t = t.clin_column_style({"Visit 1": Look(align="right")})          # names that are not identifiers
t = t.clin_column_style(AVAL=Look(align="right"), apply_to="both")  # body and the column's label
```

`apply_to` is `"body"` (default), `"header"` (the column's own label, in the bottom header row) or
`"both"`. Upper header cells belong to several columns and are styled by level with
`clin_part_style(header={...})`. A column that is not on a given page (with `clin_alt_pages`) simply
has no cells there.

## Rows

Rows are chosen by a variable in the data, so a style follows its row to whatever page it lands on.

```python
# bold every row whose "rowtype" is "category", and hide the rowtype column
t = t.clin_row_style("rowtype", {"category": Look(bold=True)}, drop=True)

# italicise rows where the flag column holds any value, in two columns only
t = t.clin_row_style("flag", Look(italic=True), columns=["AETERM", "AEDECOD"])
```

With a `Look`, every row where `by` holds a value (not missing and not empty) gets it. With a mapping,
a row whose value equals a key gets that key's look. Several calls combine; where two set the same
field of the same cell, the later call wins.

## Rules

Horizontal rules are set by position with `clin_rules`, using `Rule(width, color, style)`: width in
points from 0.25 to 12 (rounded to 1/8 pt), colour as six hex digits, style `"solid"`, `"double"`,
`"dotted"` or `"dashed"`. `None` removes a rule; a position not named keeps its rule.

| Position | Drawn | Default |
|---|---|---|
| `above_header` | at the top of the column header (replaced by the group label's rule when there is a label) | 1 pt grey `#666666` |
| `under_header` | under the column header, across the table | 1 pt grey `#666666` |
| `under_spanners` | under the upper header cells (see `clin_spanner_rule`) | 1 pt black |
| `under_group_label` | under the group label row | 1 pt black |
| `end_of_body` | under the last body row of each page | none |
| `above_caption` | above the caption row (on a page with a caption, it takes the place of `end_of_body` when both are set: one rule is drawn between the last body row and the caption) | none |
| `above_footnotes` | above the footnotes | 1 pt black |
| `above_footnote_page` | above the footnote page's text | 1 pt black |
| `under_titles` | under the titles | none |

```python
from clinify import Rule

t = t.clin_rules(end_of_body=Rule(0.5), above_header=None)
t = t.clin_rules(under_header=Rule(1, "#000000", "double"))
```

A `ClinDoc` takes the last three positions. `clin_spanner_rule(border=...)` is the clinify way to set
the spanner rule and the header rows it applies to.

Rules are horizontal only and sit at these positions; there are no vertical rules, no merged cells in
the body, and one look per cell (no mixed formatting inside a cell).

## Spacing

Vertical spacing has its own functions, which take precedence over `space_above`/`space_below` in a
look where they apply: `clin_header_pad` for header rows, `clin_group_pad` and `rule_to_body` for
body rows, and `clin_row_height(header_leading=)` for the lines inside header cells. Column widths
are set with `clin_col_widths`. See [Getting started](getting-started.md#row-heights-and-spacing).

## House styles

A `HouseStyle` keeps a company's or a study's conventions in one value, to be registered once:

```python
import clinify
from clinify import HouseStyle, Look, Rule

house = (HouseStyle()
         .with_parts(table=Look(font="Arial", size=8),
                     titles=Look(font="Arial", size=8),
                     footnotes=Look(font="Arial", size=8))
         .with_columns(AESEV=Look(align="center"))       # any table with an AESEV column
         .with_rules(above_header=Rule(0.75), under_header=Rule(0.75), end_of_body=Rule(0.75)))
clinify.options.set(house_style=house)
```

A registered house style is laid over the library's: what it sets replaces the library's choice, and
what it leaves out (for example the bottom alignment of header cells) stays as the library has it.
Tables created after `options.set` start from it. `clin_house_style(t, house)` sets it for one table
or document.

## Which instruction wins

For every cell, each formatting field is decided by the most particular instruction that sets it:

1. the document base: Courier New, 9 pt, black, left-aligned, no emphasis;
2. the house style: its parts (`table` first, then the cell's part, then a level or line), then its
   columns;
3. the surface defaults (for example, single-part titles centred; see [Options](options.md));
4. part styles: `table`, then the cell's part, then a level or line;
5. column styles;
6. row styles, in the order they were called.

So a column style beats a part style and a row style beats both, whatever order the program calls
them in, and a reviewer can tell from each call what it governs.
