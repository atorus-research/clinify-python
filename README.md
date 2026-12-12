# clinify (Python)

Clinical tables and listings for Microsoft Word, for Python.

This library is being written under a clean-room process: it is implemented only from an
independent specification (`atorus-research/clinify-cleanroom-spec`, tag `spec-v1`), the input pack
that accompanies it, and the public Word file-format standards. See `CLEANROOM.md`.

Licensed under the Apache License, Version 2.0 (`LICENSE`).

## Status

Work in progress; see `STATUS.md`. Quick start:

```python
import pandas as pd
from clinify import clintable, write_clindoc

ct = (clintable(df)
      .clin_group_by("USUBJID")
      .clin_page_by(max_rows=20)
      .clin_add_titles([("Protocol: XYZ", "Page {PAGE} of {NUMPAGES}"), "Listing 16.2.7"]))
write_clindoc(ct, "listing.docx")
```

Tests: `python -m pytest` (needs the specification's `inputs/` next to this repository, or
`CLINIFY_SPEC_DIR`). Example documents: `python examples/run_cases.py`.
