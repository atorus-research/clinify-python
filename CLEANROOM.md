# Clean-room rules for this repository

Everyone who writes code here follows `PROCESS.md` in the specification repository
(`atorus-research/clinify-cleanroom-spec`, tag `spec-v1`), in the **Implementer** role.

- Allowed sources: that repository's `spec/`, `inputs/`, `QUESTIONS.md`; ECMA-376, [MS-OI29500] and
  [MS-DOCX]; documentation for Python, numpy, pandas, polars and the Python packaging tools.
- Prohibited: everything listed as prohibited in `PROCESS.md`, including any existing table-formatting
  library (its code, documentation or API), the R package this project is independent of, its
  companion Word package, and any earlier Python port of clinify.
- Dependencies must be under permissive licences. Do not add a dependency that provides a Word table
  API.
- Questions go in `QUESTIONS.md` in this repository; the coordinator routes them and records answers.
- Every session appends what it consulted to `IMPLEMENTER_LOG.md`.
