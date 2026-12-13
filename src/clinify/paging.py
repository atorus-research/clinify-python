"""Pagination (spec 04): a ``TableSpec`` becomes a ``PagePlan`` of row indices and columns."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Sequence

from . import _vec as V
from .defaults import DEFAULT_ROWS_ALT
from .frames import _is_missing_scalar


@dataclass(frozen=True)
class PlannedPage:
    """One planned page of a table, as returned by [`ClinTable.pages`][clinify.ClinTable.pages].

    Attributes:
        rows: Row positions in the data (0-based, ascending, contiguous): a numpy array when numpy
            is installed, otherwise a ``range``.
        columns: The displayed columns on this page, in order.
        label: The group label values (one per ``group_by`` column), or ``None``.
        caption: The caption printed under the last row, or ``None``.
        table_index: Position of the table in its document (0 for the first).
        alt_index: Which column group of [`clin_alt_pages`][clinify.clin_alt_pages] the page shows
            (0 without it).
    """

    # Row indices into the data, ascending and contiguous: an int64 numpy array when numpy is
    # available, else a ``range`` (numpy is optional: answer to Q-4).
    rows: Sequence[int]
    columns: tuple[str, ...]
    label: Optional[tuple[str, ...]]
    caption: Optional[str]
    table_index: int = 0
    alt_index: int = 0

    def __eq__(self, other):  # rows may be a numpy array, whose == is element-wise, so compare by hand
        if not isinstance(other, PlannedPage):
            return NotImplemented
        return (
            V.same_indices(self.rows, other.rows)
            and self.columns == other.columns
            and self.label == other.label
            and self.caption == other.caption
            and self.table_index == other.table_index
            and self.alt_index == other.alt_index
        )

    __hash__ = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# break tests (04 §4.2)


def changed(data, col: str):
    """True at row i when rows i-1 and i are both non-missing and differ (row 0: False)."""
    return V.changed(data.raw(col), data.missing(col))


def notempty(data, col: str):
    """True at row i when the value is neither missing nor the empty string."""
    return V.notempty(data.raw(col), data.missing(col))


def starts(data, col: str, when: str):
    """Rows that start a group of ``col``; row 0 always does."""
    s = notempty(data, col) if when == "notempty" else changed(data, col)
    return V.with_first(s)


# ---------------------------------------------------------------------------
# columns (04 §4.4)


def displayed_columns(spec) -> tuple[str, ...]:
    """All columns shown anywhere in the table, in display order."""
    p = spec.paging
    if p.alt is not None:
        out = list(p.alt.key_cols)
        for g in p.alt.col_groups:
            out.extend(g)
        return tuple(out)
    return _base_columns(spec)


def _base_columns(spec) -> tuple[str, ...]:
    p = spec.paging
    drop = set(spec.hidden)
    if p.page_by:
        drop.add(p.page_by)
    drop.update(p.group_by)
    if p.caption_by:
        drop.add(p.caption_by)
    return tuple(n for n in spec.data.names if n not in drop)


def column_sets(spec) -> list[tuple[str, ...]]:
    p = spec.paging
    if p.alt is not None:
        return [tuple(p.alt.key_cols) + tuple(g) for g in p.alt.col_groups]
    return [_base_columns(spec)]


def row_limit(spec) -> Optional[int]:
    p = spec.paging
    if p.page_by_called:
        return None if p.page_by is not None else p.max_rows
    if p.alt is not None:
        return DEFAULT_ROWS_ALT  # Q7
    return None


# ---------------------------------------------------------------------------
# the plan


def break_flags(spec):
    data = spec.data
    p = spec.paging
    n = data.n_rows
    brk = V.falses(n)
    if p.page_by:
        brk = V.either(brk, changed(data, p.page_by))
    cols = list(p.group_by) + ([p.caption_by] if p.caption_by else [])
    for g in cols:
        brk = V.either(brk, notempty(data, g) if p.when == "notempty" else changed(data, g))
    return V.with_first(brk)


def row_pages(spec) -> list:
    n = spec.data.n_rows
    if n == 0:
        return [V.index_run(0, 0)]
    brk = break_flags(spec)
    limit = row_limit(spec)
    bounds = V.true_positions(brk) + [n]
    out = []
    for a, b in zip(bounds, bounds[1:]):
        step = limit or (b - a)
        for s in range(a, b, step):
            out.append(V.index_run(s, min(s + step, b)))
    return out


def _filled_index(data, col: str):
    """Index of the last row <= i where ``col`` is not empty (-1 if none)."""
    return V.last_true_index(notempty(data, col))


def plan_pages(spec, table_index: int = 0) -> tuple[PlannedPage, ...]:
    """Build the page plan of one table (04 §4.3-4.5)."""
    data = spec.data
    p = spec.paging
    pages_rows = row_pages(spec)
    sets = column_sets(spec)
    fill = {}
    for g in list(p.group_by) + ([p.caption_by] if p.caption_by else []):
        fill[g] = (_filled_index(data, g), data.text(g))

    def filled(g: str, i: int) -> Optional[str]:
        idx, text = fill[g]
        j = int(idx[i])
        return None if j < 0 else text[j]

    out = []
    for rows in pages_rows:
        first = int(rows[0]) if len(rows) else None
        label = None
        caption = None
        if p.group_by and first is not None:
            label = tuple(filled(g, first) for g in p.group_by)
        if p.caption_by and first is not None:
            caption = filled(p.caption_by, first)
        for k, cols in enumerate(sets):
            out.append(PlannedPage(rows, cols, label, caption, table_index, k))
    return tuple(out)


# ---------------------------------------------------------------------------
# make_grouped_pagenums (01 §4.14)


def _key(v: Any):
    if _is_missing_scalar(v):
        return ("<missing>",)
    try:
        hash(v)
        return v
    except TypeError:
        return repr(v)


def make_grouped_pagenums(var: Sequence, rows: int):
    """Number pages for data sorted by group, at most ``rows`` items a page within each group.

    Useful for building a ``page_by`` column yourself. Numbering starts at 1 and increases across
    groups; each group starts a new page.

    Args:
        var: The group values, presorted so that each group's values are together: a sequence,
            numpy array, pandas Series or polars Series.
        rows: Maximum items per page, at least 1.

    Returns:
        A list of page numbers (a numpy array if ``var`` is one), one per item.

    Raises:
        ValueError: ``var`` is not presorted by group, or ``rows`` is less than 1.
        TypeError: ``rows`` is not an integer.

    Example:
        ```python
        make_grouped_pagenums(["a"] * 7 + ["b"] * 3, 5)   # [1, 1, 1, 1, 1, 2, 2, 3, 3, 3]
        ```
    """
    if not V.is_integer(rows):
        raise TypeError("rows must be an integer")
    if rows < 1:
        raise ValueError("rows must be >= 1")
    is_np = V.is_array(var)
    mod = type(var).__module__ or ""
    if mod.startswith("pandas") or mod.startswith("polars"):
        values = var.to_list()
    else:
        values = list(var)
    out: list[int] = []
    seen: set = set()
    page = 0
    prev = object()
    count = 0
    for v in values:
        k = _key(v)
        if not out or k != prev:
            if k in seen:
                raise ValueError("var must be presorted by group")
            seen.add(k)
            prev = k
            page += 1
            count = 0
        elif count == rows:
            page += 1
            count = 0
        count += 1
        out.append(page)
    if is_np:  # numpy is installed when a numpy array is passed
        import numpy

        return numpy.asarray(out, dtype=numpy.int64)
    return out


__all__ = ["PlannedPage", "plan_pages", "make_grouped_pagenums"]
