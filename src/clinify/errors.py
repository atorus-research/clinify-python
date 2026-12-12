"""Exceptions raised by clinify (spec 01 §1.1 item 6)."""

from __future__ import annotations


class ClinifyError(Exception):
    """Base class of every exception raised by the library."""


class ClinColumnError(ClinifyError, KeyError):
    """A column name that is not in the table's data."""

    def __init__(self, names, valid):
        if isinstance(names, str):
            names = [names]
        self.names = list(names)
        self.valid = list(valid)
        msg = "unknown column(s) %s; valid names are: %s" % (
            ", ".join(repr(n) for n in self.names),
            ", ".join(repr(v) for v in self.valid),
        )
        super().__init__(msg)

    def __str__(self) -> str:  # KeyError would otherwise show the repr of the message
        return self.args[0]


class ClinPaginationError(ClinifyError, ValueError):
    """A problem found while planning pages."""
