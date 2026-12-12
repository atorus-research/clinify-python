# Options and defaults

## Page setup

Documents are written on the page given by the option `docx`, a `PageSetup`. The default is US
Letter, landscape, with Word's default 1 in margins and 0.5 in header and footer distances:

```python
from clinify import PageSetup

PageSetup()                         # 15840 x 12240 twips, landscape, margins 1440, header/footer 720
PageSetup.letter("portrait")
PageSetup.a4()                      # 16838 x 11906 twips, landscape, other values as letter()
PageSetup.from_inches(width=11, height=8.5, margin_left=0.75, margin_right=0.75)
```

Lengths are in twips (1/20 pt; 1440 to the inch). `width` and `height` are those of the page as laid
out, so in landscape `width` is the long edge. The header and footer distances are measured from the
top and bottom edges of the page to the titles and footnotes.

The table width used by `clin_col_widths` is the page width minus the left and right margins;
`clin_default_table_width()` returns it in inches (9.0 for the default page).

## The option registry

`clinify.options` holds the settings that apply to every table:

```python
import clinify
from clinify import PageSetup

clinify.options.get("docx")                         # the current PageSetup
clinify.options.set(docx=PageSetup.a4())            # from now on
with clinify.options.using(docx=PageSetup.a4(), preview_pages=5):
    clinify.write_clindoc(t, "a4.docx")             # only inside the block
clinify.options.reset()                             # back to the library's values
```

| Key | Value | Used |
|---|---|---|
| `docx` | `PageSetup` | when a document is written; `clinify_docx_default()` returns it |
| `titles`, `footnotes`, `table`, `caption`, `grouplabel` | a function taking and returning a `ClinTable` | when `clintable` creates a table: each applies the house look of one surface |
| `house_style` | `HouseStyle` ([Appearance](appearance.md#house-styles)) | when `clintable` creates a table |
| `preview_pages` | integer ≥ 0, default 3 | the number of pages an HTML preview shows |

`options.using(...)` restores the earlier values when the block ends, and is safe to use from
threads and asynchronous code (each context sees its own values).

## Surface defaults

```python
clinify_titles_default(t)
clinify_footnotes_default(t)
clinify_table_default(t)
clinify_caption_default(t)
clinify_grouplabel_default(t)
```

These apply the library's look for one surface: titles (single-part lines centred), footnotes and
footnote page (left), the table (header, body), the caption and the group label. `clintable` applies
them, or the functions registered in their place, when it creates a table. Calling one again later
resets that surface: its look returns to the default and any `clin_part_style` given to its parts is
removed. Column and row styles, rules and spacing are not touched. Extra keyword arguments are
accepted and ignored, as in R.

A team default written after R clinify's pattern can be registered as is:

```python
def our_titles(t, **kwargs):
    return t.clin_part_style(titles=Look(bold=True)).clin_replace_pagenums()

clinify.options.set(titles=our_titles)
```

Page-number fields do not depend on these functions: `{PAGE}` and `{NUMPAGES}` in titles and
footnotes always become fields, and `clin_replace_pagenums` has nothing left to do.

## numpy

numpy is used when installed and is otherwise not needed. To compare speed without it, set the
environment variable `CLINIFY_NO_NUMPY=1` before importing clinify; the documents written are the
same.
