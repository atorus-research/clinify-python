"""An adverse event listing: one subject per group, at most 12 rows a page."""
import random

import pandas as pd

from clinify import clintable, write_clindoc

# Made-up data: 5 subjects with 4 to 16 adverse events each.
rng = random.Random(2208)
terms = ["Headache", "Nausea", "Dizziness", "Fatigue", "Rash", "Cough", "Back pain", "Insomnia"]
rows = []
for s in range(1, 6):
    arm = ["Placebo", "Drug A 10 mg", "Drug A 20 mg"][s % 3]
    for e in range(rng.randint(4, 16)):
        day = rng.randint(1, 80)
        rows.append({
            "USUBJID": "HLW-2208-%03d" % s, "ARM": arm, "AETERM": rng.choice(terms),
            "AESTDTC": "2026-03-%02d" % (day % 28 + 1), "AEENDTC": "2026-04-%02d" % (day % 27 + 2),
            "AESEV": rng.choice(["MILD", "MODERATE", "SEVERE"]), "AESER": rng.choice(["N", "N", "Y"]),
            "AEOUT": rng.choice(["RECOVERED", "RECOVERING", "NOT RECOVERED"]),
        })
dat = pd.DataFrame(rows)

ct = (
    clintable(dat)
    .clin_group_by("USUBJID")              # each subject opens a fresh page under its own label
    .clin_page_by(max_rows=12)             # long subjects continue, twelve rows at a time
    .clin_column_headers(ARM=["Treatment", "Arm"], AETERM=["Adverse Event", "Term"],
                         AESTDTC=["Dates", "Start"], AEENDTC=["Dates", "End"],
                         AESEV="Severity", AESER="Serious", AEOUT="Outcome")
    .clin_col_widths(ARM=.18, AETERM=.24, AESTDTC=.11, AEENDTC=.11, AESEV=.11, AESER=.08, AEOUT=.17)
    .clin_add_titles([("Protocol: HLW-2208", "Page {PAGE} of {NUMPAGES}"), "Listing 16.2.7",
                      "Adverse Events"])
    .clin_add_footnotes([("Source: ADAE", "Program: ae_listing.py")])
)
write_clindoc(ct, "ae_listing.docx")
