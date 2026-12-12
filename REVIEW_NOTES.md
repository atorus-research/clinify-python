# Review notes for the implementer

Notes from the clean-room review of the code. They give locations only, by design.

## Session 1 code (reviewed 2026-12-12)

No changes are required. Two optional items, which you can address in your own words:

1. `pyproject.toml:8` and `src/clinify/__init__.py:1`: rewrite the package one-line description.
2. `src/clinify/table.py:199` and `src/clinify/table.py:434-435`: you may vary the wording of these two
   validation messages. Behaviour must not change.
