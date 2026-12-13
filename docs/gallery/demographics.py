"""A demographics summary: two header levels, a spanner, padded blocks and styled rows."""
import pandas as pd

from clinify import Look, Rule, clintable, write_clindoc

# Made-up summary statistics, already formatted as text.
blocks = [
    ("Age (years)", ["n", "Mean (SD)", "Median", "Min, Max"],
     [["86", "84", "84"], ["75.2 (8.59)", "75.7 (8.29)", "74.4 (7.89)"], ["76.0", "77.5", "76.0"],
      ["52, 89", "56, 88", "56, 88"]]),
    ("Sex, n (%)", ["Female", "Male"],
     [["53 (61.6%)", "50 (59.5%)", "40 (47.6%)"], ["33 (38.4%)", "34 (40.5%)", "44 (52.4%)"]]),
    ("Race, n (%)", ["White", "Black or African American", "Other"],
     [["78 (90.7%)", "78 (92.9%)", "74 (88.1%)"], [" 8 ( 9.3%)", " 6 ( 7.1%)", " 9 (10.7%)"],
      [" 0", " 0", " 1 ( 1.2%)"]]),
]
rows = []
for b, (label, stats, values) in enumerate(blocks):
    rows.append({"row_label1": label, "row_label2": "", "pbo": "", "low": "", "high": "",
                 "rowtype": "category", "grp": b})
    for stat, (pbo, low, high) in zip(stats, values):
        rows.append({"row_label1": "", "row_label2": stat, "pbo": pbo, "low": low, "high": high,
                     "rowtype": "statistic", "grp": b})
dat = pd.DataFrame(rows)

centred = Look(align="center")
ct = (
    clintable(dat)
    .clin_auto_page("grp", drop=True)                  # Word breaks pages only between blocks
    .clin_group_pad("row_label1", when="notempty")     # space above each characteristic
    .clin_column_headers(row_label1="", row_label2="",
                         pbo="Placebo\n(N=86)",
                         low=["Drug A", "10 mg\n(N=84)"],
                         high=["Drug A", "20 mg\n(N=84)"])
    .clin_col_widths(row_label1=.2, row_label2=.3, pbo=.16, low=.16, high=.16)
    .clin_spanner_rule()
    .clin_header_pad(rule_to_body=6)
    .clin_row_style("rowtype", {"category": Look(bold=True)}, drop=True)
    .clin_part_style(header=centred)
    .clin_column_style(pbo=centred, low=centred, high=centred)
    .clin_rules(end_of_body=Rule(1, "#666666"))
    .clin_table_align("center")
    .clin_add_titles([("Protocol: HLW-2208", "Page {PAGE} of {NUMPAGES}"), "Table 14-2.01",
                      "Summary of Demographic and Baseline Characteristics"])
    .clin_add_footnotes([("Source: ADSL", "Program: demographics.py")])
)
write_clindoc(ct, "demographics.docx")
