# Microsoft Word check, 2026-12-12

Facts recorded by the coordinator. The implementer cannot run Word, so the coordinator ran it and
reports what it measured. No interpretation or suggested fix is given here.

## Environment

- Microsoft Word for Mac 16.115.3 (macOS). PDFs exported with Word's own "Save As PDF".
- Documents: `examples/run_cases.py` at commit `695aa6d`. Every part except `docProps/core.xml`
  (timestamps) is byte-identical to the documents that were opened in Word.
- Comparison: `python examples/geometry.py compare <case> <pdf>` at `695aa6d`, default tolerance
  0.5 pt. The full reports are in `2026-12-12/<case>.txt` and `.json`.

## V1 (09 §9.4)

A new blank document created in Word, switched to landscape and saved, has this section:

```xml
<w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/>
<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>
```

This matches the values the spec expects.

## The three cases

| Case | Pages in Word | Reference pages | Word page sizes (pt) |
|---|---|---|---|
| demog | 2 | 1 | page 1: 842 × 595.25; page 2: 612 × 792 |
| alt | 12 | 11 | pages 1–11: 842 × 595.25; page 12: 612 × 792 |
| listing | 41 | 40 | pages 1–40: 842 × 595.25; page 41: 612 × 792 |

1. **An extra last page in every case.** The last page in Word is portrait US Letter (612 × 792 pt).
   It shows only the page header (titles) and page footer, cut off at the right edge, and no
   table body. LibreOffice does not show this page. Because of it, every "Page x of N" shows N one
   higher than the reference. That is the cause of every "words missing / not in the reference"
   line in the reports.
2. **Horizontal rules drawn higher than in the reference.** Every word on every page is within
   the 0.5 pt tolerance. The only other differences are rules:
   - demog and alt: the `#666666` rule at the reference top 131.55 (demog) or 131.80 (alt) is drawn
     0.75–1.00 pt higher in Word, on every page.
   - listing: the `#000000` rule at the reference top 120.30 is drawn 1.00 pt higher, and the
     `#666666` rule at the reference top 145.55 is drawn 2.00 pt higher, on every page.

V2–V6 have not been run yet. They need test documents (09 §9.4) that the coordinator can open in
Word.
