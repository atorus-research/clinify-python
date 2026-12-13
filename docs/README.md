# clinify for Python — user guide

clinify turns a data frame into a clinical table or listing in a Word document: it splits the data
into pages the way a statistical programmer specifies (by a page variable, a fixed number of rows,
groups, or several column sets per page), adds titles and footnotes with page numbers, and writes a
`.docx` file directly, without Word.

| Page | What it covers |
|---|---|
| [Getting started](getting-started.md) | installing, a first listing, how calls chain, pagination, headers, widths, spacing, titles and footnotes, documents of several tables, previews |
| [Worked examples](examples.md) | the three reference cases — a demographics summary, a listing with column sets, and an adverse event listing — line by line |
| [Appearance](appearance.md) | fonts, emphasis, alignment, colours, rules and spacing: `Look`, `Rule`, part, column and row styles, house styles, and which instruction wins |
| [Options and defaults](options.md) | page setup, the option registry, surface defaults and the house style |
| [Caveats](caveats.md) | what the library does not decide or cannot know, and where Word has the last word |

The same pages, with the API reference and rendered examples, are published at
https://atorus-research.github.io/clinify-python/. The library was written from an independent
specification; see `CLEANROOM.md` in the repository root.
