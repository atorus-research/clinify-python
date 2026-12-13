# clinify for Python

Write paginated clinical study tables and listings to Word `.docx` files from Python.

clinify for Python is a port of the R package clinify into Python. It keeps R clinify's functions
and arguments, so a program written for R clinify carries over call by call.

clinify turns a data frame into a clinical table or listing in a Word document: it splits the data
into pages the way a statistical programmer specifies (by a page variable, a fixed number of rows,
groups, or several column sets per page), adds titles and footnotes with page numbers, and writes a
`.docx` file directly, without Word.

## Installing

The library itself needs only the Python standard library. Data comes from a pandas or polars
data frame, so install the one you use; numpy, when installed, speeds up pagination:

```
pip install "clinify[pandas]"         # pandas (brings numpy)
pip install "clinify[polars,numpy]"   # polars, with numpy's vectorised paths
pip install "clinify[polars]"         # polars, plain Python (no numpy)
```

The documents written are the same with or without numpy.

## Quick start

```python
import pandas as pd
from clinify import clintable, write_clindoc

ct = (clintable(df)
      .clin_group_by("USUBJID")
      .clin_page_by(max_rows=20)
      .clin_add_titles([("Protocol: HLW-2208", "Page {PAGE} of {NUMPAGES}"), "Listing 16.2.7"]))
write_clindoc(ct, "listing.docx")
```

See [Rendered examples](rendered-examples.md) for complete programs and the pages they produce.

## Where to go next

| Page | What it covers |
|---|---|
| [Getting started](getting-started.md) | installing, a first listing, how calls chain, pagination, headers, widths, spacing, titles and footnotes, documents of several tables, previews |
| [Worked examples](examples.md) | the three reference cases — a demographics summary, a listing with column sets, and an adverse event listing — line by line |
| [Appearance](appearance.md) | fonts, emphasis, alignment, colours, rules and spacing: `Look`, `Rule`, part, column and row styles, house styles, and which instruction wins |
| [Options and defaults](options.md) | page setup, the option registry, surface defaults and the house style |
| [Caveats](caveats.md) | what the library does not decide or cannot know, and where Word has the last word |
| [API reference](api/index.md) | every public function and class, from the docstrings |

## How it was written

clinify for Python was written under a clean-room process. It was implemented only from an
independent specification, the input pack that accompanies it (R clinify's reference pages and
reference outputs) and the public Word file-format standards; see
[`CLEANROOM.md`](https://github.com/atorus-research/clinify-python/blob/main/CLEANROOM.md).

clinify for Python is copyright © 2026 Atorus Research and licensed under the
[Apache License, Version 2.0](license.md).
