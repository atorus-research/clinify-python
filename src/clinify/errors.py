"""Exceptions raised by clinify (spec 01 §1.1 item 6)."""

from __future__ import annotations


class ClinifyError(Exception):
    """Base class of the library's own exceptions.

    Raised directly for a problem found while writing (for example column widths that leave no
    room for the other columns). Bad arguments raise the built-in ``ValueError`` and ``TypeError``
    when the call is made; [`ClinColumnError`][clinify.ClinColumnError] is also a ``KeyError`` and
    [`ClinPaginationError`][clinify.ClinPaginationError] also a ``ValueError``.
    """


class ClinColumnError(ClinifyError, KeyError):
    """A column name that is not in the table's data (also a ``KeyError``).

    The message lists the valid names.

    Attributes:
        names: The unknown names.
        valid: The column names of the data.
    """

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
    """A problem found while planning pages (also a ``ValueError``)."""
