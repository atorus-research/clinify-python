# clinify (Python)

Write paginated clinical study tables and listings to Word .docx files from Python.

clinify for Python is a port of the R package clinify into Python. It keeps R clinify's functions
and arguments, so a program written for R clinify carries over call by call.

clinify for Python was written under a clean-room process: it was implemented only from an
independent specification (`atorus-research/clinify-cleanroom-spec`, tag `spec-v2`), the input pack
that accompanies it, and the public Word file-format standards. See `CLEANROOM.md`.

Copyright 2026 Atorus Research. Licensed under the Apache License, Version 2.0 (`LICENSE`).

## Installing

The library itself needs only the Python standard library. Data comes from a pandas or polars
data frame, so install the one you use; numpy, when installed, speeds up pagination:

```
pip install "clinify[pandas]"         # pandas (brings numpy)
pip install "clinify[polars,numpy]"   # polars, with numpy's vectorised paths
pip install "clinify[polars]"         # polars, plain Python (no numpy)
```

The documents written are the same with or without numpy.

## Documentation

**https://atorus-research.github.io/clinify-python/**: getting started, worked examples, the
appearance API, options, caveats, rendered examples and the API reference. The guide's source is in
[`docs/`](docs/README.md); build the site locally with `pip install -e ".[docs]"` and
`mkdocs serve`.

## Quick start

Version 0.1.0 is the first release (`CHANGELOG.md`).

```python
import pandas as pd
from clinify import clintable, write_clindoc

ct = (clintable(df)
      .clin_group_by("USUBJID")
      .clin_page_by(max_rows=20)
      .clin_add_titles([("Protocol: HLW-2208", "Page {PAGE} of {NUMPAGES}"), "Listing 16.2.7"]))
write_clindoc(ct, "listing.docx")
```

Tests: `python -m pytest` (needs the specification's `inputs/` next to this repository, or
`CLINIFY_SPEC_DIR`). Example documents: `python examples/run_cases.py`.
