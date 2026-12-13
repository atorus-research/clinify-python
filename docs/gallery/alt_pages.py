"""Column sets across pages: key columns repeated, a group label, captions and a footnote page."""
import pandas as pd

from clinify import clintable, write_clindoc

# Made-up laboratory values: 2 parameters x 15 subjects, 7 visits each.
rows = []
for param, base in (("Glucose (mmol/L)", 5.0), ("Potassium (mmol/L)", 4.0)):
    for s in range(1, 16):
        vals = ["%.1f" % (base + ((s * 7 + v * 3) % 11 - 5) / 10) for v in range(7)]
        rows.append(dict(zip(["SUBJ", "ARM", "BL", "W2", "W4", "W8", "W12", "W16", "W24"],
                             ["HLW-%03d" % s, "Drug A" if s % 2 else "Placebo"] + vals),
                         PARAM=param, NOTE="Values outside the range are flagged in Listing 16.2.8"))
dat = pd.DataFrame(rows)

ct = (
    clintable(dat)
    .clin_page_by(max_rows=10)
    .clin_group_by("PARAM", caption_by="NOTE")
    .clin_alt_pages(key_cols=["SUBJ", "ARM"],
                    col_groups=[["BL", "W2", "W4", "W8"], ["W12", "W16", "W24"]])
    .clin_column_headers(SUBJ="Subject", ARM="Arm", BL="Baseline", W2="Week 2", W4="Week 4",
                         W8="Week 8", W12="Week 12", W16="Week 16", W24="Week 24")
    .clin_col_widths(SUBJ=.15, ARM=.15)
    .clin_row_height(body=14)                # at least 14 pt a row
    .clin_add_titles([("Protocol: HLW-2208", "Page {PAGE} of {NUMPAGES}"), "Listing 16.2.6",
                      "Laboratory Values by Visit"])
    .clin_add_footnotes(["Visits after week 8 are on the following page of each subject block."])
    .clin_add_footnote_page(["Abbreviations: SUBJ = subject identifier.",
                             ("Units: SI", "Normal ranges: central laboratory")])
)
write_clindoc(ct, "alt_pages.docx")
