"""Seeded generator modelled on the listing case data (spec 09 §9.5)."""

import importlib.util
import random

ARMS = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
TERMS = ["NAUSEA", "APPLICATION SITE PRURITUS", "DIZZINESS", "ERYTHEMA", "HEADACHE", "DIARRHOEA",
         "APPLICATION SITE ERYTHEMA", "FATIGUE", "VOMITING", "COUGH"]
SEV = ["MILD", "MODERATE", "SEVERE"]
OUT = ["RECOVERED/RESOLVED", "NOT RECOVERED/NOT RESOLVED", "FATAL"]


def listing_frame(n_rows: int, rows_per_subject: int = 25, seed: int = 7, engine: str = None):
    """A pandas frame when pandas is installed, else polars (``engine`` overrides)."""
    rnd = random.Random(seed)
    n_subj = (n_rows + rows_per_subject - 1) // rows_per_subject
    cols = {k: [] for k in ("USUBJID", "ARM", "AETERM", "AESTDTC", "AEENDTC", "AESEV", "AESER", "AEOUT")}
    for s in range(n_subj):
        arm = rnd.choice(ARMS)
        for _ in range(min(rows_per_subject, n_rows - s * rows_per_subject)):
            cols["USUBJID"].append("CDISC01-%04d" % (s + 1))
            cols["ARM"].append(arm)
            cols["AETERM"].append(rnd.choice(TERMS))
            cols["AESTDTC"].append("2025-%02d-%02d" % (rnd.randint(1, 12), rnd.randint(1, 28)))
            cols["AEENDTC"].append("2025-%02d-%02d" % (rnd.randint(1, 12), rnd.randint(1, 28)))
            cols["AESEV"].append(rnd.choice(SEV))
            cols["AESER"].append(rnd.choice("YN"))
            cols["AEOUT"].append(rnd.choice(OUT))
    if engine is None:
        engine = "pandas" if importlib.util.find_spec("pandas") else "polars"
    if engine == "polars":
        import polars as pl

        return pl.DataFrame(cols)
    import pandas as pd

    return pd.DataFrame(cols)
