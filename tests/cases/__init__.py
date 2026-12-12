"""The three case programs of the specification in Python (spec 09 §9.1).

Each mirrors ``inputs/cases/<case>/program.R`` line for line.  The reference PDFs were
produced with centred tables on A4 landscape, so every table calls
``clin_table_align("center")`` and documents are written with ``CASE_PAGE``.
"""

from __future__ import annotations

import importlib.util
import pathlib

import clinify
from clinify import Look, PageSetup, clintable, write_clindoc

# pandas when installed (it needs numpy), else polars: the no-numpy test job uses polars.
DEFAULT_ENGINE = "pandas" if importlib.util.find_spec("pandas") else "polars"

CASE_PAGE = PageSetup(
    width=16838, height=11906, orientation="landscape",  # A4 landscape
    margin_top=1417, margin_bottom=1417, margin_left=1417, margin_right=1417,
    header=705, footer=705,  # spec 05 §5.3.2
)


def write_case(x, path) -> None:
    with clinify.options.using(docx=CASE_PAGE):
        write_clindoc(x, path)


def read_case(inputs: pathlib.Path, case: str, engine: str = None):
    path = inputs / "cases" / case / "data.csv"
    if (engine or DEFAULT_ENGINE) == "polars":
        import polars as pl

        return pl.read_csv(path, infer_schema_length=0)
    import pandas as pd

    return pd.read_csv(path, dtype=str, keep_default_na=False)


def build_demog(inputs: pathlib.Path, engine: str = None):
    dat = read_case(inputs, "demog", engine)
    centred = Look(align="center")
    return (
        clintable(dat)
        .clin_auto_page("grp", drop=True)
        .clin_group_pad("row_label1", when="notempty")
        .clin_column_headers(
            row_label1="", row_label2="", pbo="Placebo\n(N=86)",
            low=["Xanomeline", "Low Dose\n(N=84)"], high=["Xanomeline", "High Dose\n(N=84)"],
        )
        .clin_col_widths(row_label1=.17, row_label2=.3, pbo=.176, low=.176, high=.176)
        .clin_spanner_rule()
        .clin_header_pad(rule_to_body=6)
        .clin_add_titles([("Protocol: CDISCPILOT01", "Page {PAGE} of {NUMPAGES}"), "Table 14-2.01",
                          "Summary of Demographic and Baseline Characteristics"])
        .clin_add_footnotes([("Source: ADSL", "Program: t_demog.R")])
        # the two steps described in inputs/cases/README.md:
        .clin_part_style(header=centred)
        .clin_column_style(pbo=centred, low=centred, high=centred)
        # the reference was produced with a centred table:
        .clin_table_align("center")
    )


def build_alt(inputs: pathlib.Path, engine: str = None):
    alt = read_case(inputs, "alt", engine)
    return (
        clintable(alt)
        .clin_page_by(max_rows=12)
        .clin_group_by("grp", caption_by="cap")
        .clin_alt_pages(key_cols=["id", "name"], col_groups=[["a", "b", "c"], ["d", "e"]])
        .clin_col_widths(id=.1, name=.2)
        .clin_row_height(body=14, rule="exact")
        .clin_add_titles([("Alt pages", "Page {PAGE} of {NUMPAGES}"), "Listing with groups and captions"])
        .clin_add_footnotes(["A footnote"])
        .clin_add_footnote_page(["Footnote page line 1", ("Left", "Right")])
        .clin_table_align("center")
    )


def build_listing(inputs: pathlib.Path, engine: str = None, data=None):
    dat = read_case(inputs, "listing", engine) if data is None else data
    return (
        clintable(dat)
        .clin_group_by("USUBJID")
        .clin_page_by(max_rows=20)
        .clin_column_headers(ARM=["Treatment", "Arm"], AETERM=["Adverse Event", "Term"],
                             AESTDTC=["Dates", "Start"], AEENDTC=["Dates", "End"],
                             AESEV="Severity", AESER="Serious", AEOUT="Outcome")
        .clin_col_widths(ARM=.2, AETERM=.25, AESTDTC=.1, AEENDTC=.1, AESEV=.1, AESER=.08, AEOUT=.17)
        .clin_add_titles([("Protocol: CDISCPILOT01", "Page {PAGE} of {NUMPAGES}"), "Listing 16.2.7",
                          "Adverse Events"])
        .clin_add_footnotes([("Source: ADAE", "Run: 2026-12-07")])
        .clin_table_align("center")
    )


BUILDERS = {"demog": build_demog, "alt": build_alt, "listing": build_listing}
