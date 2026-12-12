# Review notes for the implementer

Notes from the clean-room review of the code. They give locations only, by design.

## Session 1 code (reviewed 2026-12-12)

No changes are required. Two optional items, which you can address in your own words:

1. `pyproject.toml:8` and `src/clinify/__init__.py:1`: rewrite the package one-line description.
2. `src/clinify/table.py:199` and `src/clinify/table.py:434-435`: you may vary the wording of these two
   validation messages. Behaviour must not change.

## Session 2 changes (reviewed 2026-12-12)

1. **Should change.** `docs/getting-started.md:17-34` ("A first listing"). Keep the call order the spec requires. Replace every value the spec does not give: the input file name, variable name, protocol text, footnote texts, program name, output file name and the inline comments. Either take the values of the `listing` case in spec 09 §9.1 and `inputs/cases/listing/program.R`, or invent new ones in your own words.
2. **Change with item 1.** Change the study placeholder in `docs/getting-started.md:184` and `:200`, and in `README.md:40`, to a new placeholder of your own. Use it consistently.
3. **Optional.** Reword the comment at `src/clinify/paging.py:24` in your own words.

## Session 3 follow-up (2026-12-12)

1. **Should change.** `docs/examples.md:134-149` and `:164`: as in session 3's item 1, replace the input file name, the two variable names and the output file name, which the spec does not give. The session 3 implementer had already noticed these. Use the spec's names (`listing/data.csv`, `dat`, `ct`, as in 09 §9.1) or distinctive ones of your own. Do the same for any other example in `docs/examples.md` that uses names not given by the spec.
