"""``ClinTable``, ``clintable`` and the ``clin_*`` configuration functions (spec 01 §3-4, 03 §3.3)."""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal, Mapping, Optional, Sequence

from .errors import ClinColumnError
from .frames import FrameAdapter, adapt
from .look import HouseStyle, PartStyle, Rule, RowStyle
from .titles import TextBlock

WHEN = ("change", "notempty")
_UNITS = {"pt": 1.0, "in": 72.0, "cm": 72 / 2.54, "mm": 72 / 25.4}
_EMPTY: Mapping = MappingProxyType({})


def _no_entries() -> Mapping:
    """Default for mapping fields (a field default must be hashable from Python 3.11)."""
    return _EMPTY


# ---------------------------------------------------------------------------
# sub-specifications


@dataclass(frozen=True)
class HeaderSpec:
    cells: Mapping[str, tuple[str, ...]]  # column -> levels, top first (unpadded)
    merge: Any = True  # the request as given; resolved against the depth at render time


@dataclass(frozen=True)
class AltSpec:
    key_cols: tuple[str, ...]
    col_groups: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class PagingSpec:
    page_by: Optional[str] = None
    max_rows: Optional[int] = None
    page_by_called: bool = False
    group_by: tuple[str, ...] = ()
    caption_by: Optional[str] = None
    when: str = "change"
    alt: Optional[AltSpec] = None


@dataclass(frozen=True)
class AutoPageSpec:
    group_var: str
    when: str = "change"
    drop: bool = False


@dataclass(frozen=True)
class GroupPadSpec:
    pad_by: str
    size: float = 9
    when: str = "change"
    drop: bool = False


@dataclass(frozen=True)
class PitchSpec:
    body: Optional[float] = None  # points
    title: Optional[float] = None
    footnote: Optional[float] = None
    header: Optional[float] = None
    header_leading: Optional[float] = None
    rule: Optional[str] = None  # "atleast" when never set
    unit: Optional[str] = None  # "pt" when never set

    @property
    def effective_rule(self) -> str:
        return self.rule or "atleast"


@dataclass(frozen=True)
class HeaderPadSpec:
    ops: tuple[tuple[Optional[tuple[int, ...]], Optional[float], Optional[float]], ...] = ()
    rule_to_body: Optional[float] = None


@dataclass(frozen=True)
class SpannerRuleSpec:
    border: Any = True  # True, False or a Rule
    rows: Optional[tuple[int, ...]] = None


@dataclass(frozen=True)
class TableSpec:
    data: FrameAdapter
    labels: Mapping[str, str]
    header: HeaderSpec
    widths: Mapping[str, float] = dataclasses.field(default_factory=_no_entries)
    paging: PagingSpec = PagingSpec()
    auto_page: Optional[AutoPageSpec] = None
    group_pad: Optional[GroupPadSpec] = None
    pitch: PitchSpec = PitchSpec()
    header_pad: HeaderPadSpec = HeaderPadSpec()
    spanner_rule: Optional[SpannerRuleSpec] = None
    rules: Mapping[str, Optional[Rule]] = dataclasses.field(default_factory=_no_entries)
    house: Optional[HouseStyle] = None
    surface_styles: Mapping[str, PartStyle] = dataclasses.field(default_factory=_no_entries)
    part_styles: Mapping[str, PartStyle] = dataclasses.field(default_factory=_no_entries)
    column_styles: Mapping[tuple[str, str], Any] = dataclasses.field(default_factory=_no_entries)
    row_styles: tuple[RowStyle, ...] = ()
    align: str = "left"
    titles: Optional[TextBlock] = None
    footnotes: Optional[TextBlock] = None
    footnote_page: Optional[TextBlock] = None
    hidden: frozenset = frozenset()


# ---------------------------------------------------------------------------
# the table object


class ClinTable:
    """An immutable clinical table specification.

    Create one with [`clintable`][clinify.clintable]. Every ``clin_*`` function takes a table and
    returns a **new** table; the one passed in is never changed, and the data frame it was built
    from is shared, not copied. Each ``clin_*`` function that takes a table first is also a method
    of the same name, so ``clin_page_by(t, max_rows=20)`` and ``t.clin_page_by(max_rows=20)`` are
    the same call.

    ``repr(t)`` gives a one-line summary (rows, displayed columns, header depth, planned pages);
    in Jupyter a table displays as an HTML preview of its first pages.
    """

    __slots__ = ("_spec", "_plan_cache")

    def __init__(self, spec: TableSpec):
        object.__setattr__(self, "_spec", spec)
        object.__setattr__(self, "_plan_cache", None)

    def __setattr__(self, name, value):
        raise AttributeError("ClinTable is immutable; clin_* functions return a new table")

    def _replace(self, **changes) -> "ClinTable":
        return ClinTable(dataclasses.replace(self._spec, **changes))

    @property
    def spec(self) -> TableSpec:
        """The table's internal settings (read only; for inspection and tests)."""
        return self._spec

    @property
    def data(self) -> Any:
        """The data frame the table was built from (not a copy)."""
        return self._spec.data.frame()

    def pages(self):
        """The planned pages, in order.

        The plan is made from the pagination settings before anything is written, so it is a quick
        way to check a configuration. With [`clin_alt_pages`][clinify.clin_alt_pages] each row page
        appears once per column group.

        Returns:
            A tuple of [`PlannedPage`][clinify.PlannedPage].
        """
        if self._plan_cache is None:
            from .paging import plan_pages

            object.__setattr__(self, "_plan_cache", plan_pages(self._spec))
        return self._plan_cache

    def displayed_columns(self) -> tuple[str, ...]:
        """Names of the columns that are printed, in order (page, group, caption and dropped columns excluded)."""
        from .paging import displayed_columns

        return displayed_columns(self._spec)

    def header_depth(self) -> int:
        """Number of column header rows (the largest number of header levels of any column)."""
        from .render.grid import header_depth

        return header_depth(self._spec)

    def __repr__(self) -> str:
        return "<ClinTable: %d rows, %d displayed columns, header depth %d, %d planned pages>" % (
            self._spec.data.n_rows, len(self.displayed_columns()), self.header_depth(), len(self.pages()),
        )

    def to_html(self, pages: Optional[Sequence[int]] = None) -> str:
        """HTML preview of chosen pages, built from the same page plan as the Word document.

        Args:
            pages: 1-based page numbers of the document (the footnote page, if any, is page 1).
                Numbers outside the document are ignored. ``None`` shows the first pages, as many as
                the option ``preview_pages`` (3 by default).

        Returns:
            An HTML fragment.
        """
        from .preview import preview_html

        return preview_html(self, pages)

    def _repr_html_(self) -> str:
        return self.to_html()


# ---------------------------------------------------------------------------
# helpers


def _check_table(x) -> ClinTable:
    if not isinstance(x, ClinTable):
        raise TypeError("x must be a ClinTable; got %s" % type(x).__name__)
    return x


def _check_cols(x: ClinTable, cols, what: str = "column") -> None:
    names = x._spec.data.names
    if isinstance(cols, str):
        cols = [cols]
    for c in cols:
        if not isinstance(c, str):
            raise TypeError("%s names must be strings; got %r" % (what, c))
    bad = [c for c in cols if c not in names]
    if bad:
        raise ClinColumnError(bad, names)


def _check_when(when) -> str:
    if when not in WHEN:
        raise ValueError(
            "a new group starts either when the value changes ('change') or at every non-empty "
            "value ('notempty'); %r is neither" % (when,)
        )
    return when


def _check_points(v, name: str, allow_none: bool = True) -> Optional[float]:
    if v is None and allow_none:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise TypeError("%s must be a number" % name)
    if v < 0:
        raise ValueError("%s must be >= 0; got %r" % (name, v))
    return float(v)


def _split_label(label: str) -> tuple[str, ...]:
    return tuple(label.split("||"))


def _named(mapping, kwargs) -> dict:
    given = {}
    if mapping is not None:
        if not isinstance(mapping, Mapping):
            raise TypeError("the positional argument must be a mapping of column name to value")
        given.update(mapping)
    given.update(kwargs)
    return given


# ---------------------------------------------------------------------------
# creating a table (01 §3)


def clintable(
    x,
    page_by: Optional[str] = None,
    group_by: Any = None,
    use_labels: bool = True,
    coerce_character: bool = False,
    *,
    labels: Optional[Mapping[str, str]] = None,
) -> ClinTable:
    """Create a clinical table from a data frame.

    The new table has one header level (each column's label or name), no pagination (all rows
    on one planned page), equal column widths and the house style. The data are not copied or
    changed.

    Args:
        x: A pandas ``DataFrame``, a polars ``DataFrame`` (a ``LazyFrame`` is collected first) or a
            numpy structured array. Column names must be unique strings.
        page_by: Shortcut for [`clin_page_by(t, page_by)`][clinify.clin_page_by].
        group_by: Shortcut for [`clin_group_by(t, group_by)`][clinify.clin_group_by]: one column
            name or a list of names.
        use_labels: Use column labels as the column headers. A label containing ``"||"`` is split
            into header levels, top first (``"Dates||Start"``). Columns without a label use their
            name.
        coerce_character: Convert every value to its display text now, so that page and group
            breaks compare the text rather than the original values. Labels are kept.
        labels: Column labels, as a mapping of column name to label. For a pandas frame these are
            laid over ``df.attrs["labels"]``, if present; polars frames have no other source.

    Returns:
        A new [`ClinTable`][clinify.ClinTable].

    Raises:
        TypeError: ``x`` is not a supported data frame, or a column name is not a string.
        ClinColumnError: ``page_by`` or ``group_by`` names a column that is not in the data.

    Example:
        ```python
        ct = clintable(df, labels={"AETERM": "Adverse Event||Term"})
        ```
    """
    from .defaults import options

    data = adapt(x)
    if coerce_character:
        data = data.coerced()
    lab = dict(data.labels())
    if labels is not None:
        if not isinstance(labels, Mapping):
            raise TypeError("labels must be a mapping of column name to label")
        lab.update(labels)
    lab = {k: str(v) for k, v in lab.items() if k in data.names}
    cells = {}
    for n in data.names:
        text = lab.get(n, n) if use_labels else n
        cells[n] = _split_label(text)
    spec = TableSpec(
        data=data,
        labels=MappingProxyType(lab),
        header=HeaderSpec(MappingProxyType(cells), True),
        house=options.house_style(),
    )
    ct = ClinTable(spec)
    for fn in options.surface_functions():
        ct = fn(ct)
        if not isinstance(ct, ClinTable):
            raise TypeError("a registered default function must return a ClinTable")
    if page_by is not None:
        ct = clin_page_by(ct, page_by)
    if group_by is not None:
        ct = clin_group_by(ct, group_by)
    return ct


# ---------------------------------------------------------------------------
# configuring a table (01 §4)


def clin_page_by(x, page_by: Optional[str] = None, max_rows: int = 10) -> ClinTable:
    """Start a new page where a column's value changes, or after a number of rows.

    A second call replaces the first, including a ``page_by`` given to
    [`clintable`][clinify.clintable].

    Args:
        x: The table.
        page_by: A column; a new page starts wherever its value changes from the previous row
            (missing values never start a page by themselves). The column is not displayed. When
            given, ``max_rows`` is ignored.
        max_rows: Without ``page_by``: the number of body rows per page, counted again within each
            group of [`clin_group_by`][clinify.clin_group_by]. An integer of at least 1.

    Returns:
        A new table.

    Raises:
        ClinColumnError: ``page_by`` is not a column of the data.
        ValueError: ``max_rows`` is less than 1.
        TypeError: ``max_rows`` is not an integer.
    """
    _check_table(x)
    if isinstance(max_rows, bool) or not isinstance(max_rows, int):
        if isinstance(max_rows, float) and max_rows.is_integer():
            max_rows = int(max_rows)
        else:
            raise TypeError("max_rows must be an integer")
    if max_rows < 1:
        raise ValueError("max_rows must be >= 1; got %r" % max_rows)
    if page_by is not None:
        _check_cols(x, [page_by])
    paging = dataclasses.replace(
        x._spec.paging, page_by=page_by, max_rows=None if page_by is not None else max_rows, page_by_called=True
    )
    return x._replace(paging=paging)


def clin_group_by(x, group_by: Any, caption_by: Optional[str] = None, when: str = "change") -> ClinTable:
    """Start a fresh page, under a group label, where the grouping columns change.

    The value of the ``group_by`` columns on a page is printed as a label above the column headers;
    the columns themselves are hidden.

    Args:
        x: The table.
        group_by: One column name or a list of names.
        caption_by: One column. A new page also starts where it changes (or holds a value, under
            ``when="notempty"``), and its value is printed as a caption under the last body row of
            the page. Hidden.
        when: ``"change"`` starts a group where the value differs from the previous row;
            ``"notempty"`` starts one at every row where the column holds a value (for data where
            only the first row of a group is filled).

    Returns:
        A new table.

    Raises:
        ClinColumnError: A column is not in the data.
        ValueError: ``group_by`` is empty or ``when`` is not one of the two values.
    """
    _check_table(x)
    if isinstance(group_by, str):
        group_by = (group_by,)
    group_by = tuple(group_by)
    if not group_by:
        raise ValueError("group_by needs at least one column")
    _check_cols(x, group_by)
    if caption_by is not None:
        if not isinstance(caption_by, str):
            raise TypeError("caption_by must be one column name")
        _check_cols(x, [caption_by])
    _check_when(when)
    paging = dataclasses.replace(x._spec.paging, group_by=group_by, caption_by=caption_by, when=when)
    return x._replace(paging=paging)


def clin_alt_pages(x, key_cols: Sequence[str], col_groups: Sequence[Sequence[str]]) -> ClinTable:
    """Print each page of rows once per column group, with the key columns repeated first.

    Use this for data with more columns than fit across one page. Columns in neither ``key_cols``
    nor ``col_groups`` are not displayed. Without [`clin_page_by`][clinify.clin_page_by], pages hold
    20 rows.

    Args:
        x: The table.
        key_cols: Columns printed first on every page, in this order.
        col_groups: A list of column groups; each row page is printed once per group, with the
            group's columns after the key columns, in the order given.

    Returns:
        A new table.

    Raises:
        ClinColumnError: A column is not in the data.
        ValueError: A group is empty, a column is in more than one group, or a key column is also
            in a group.

    Example:
        ```python
        ct = ct.clin_alt_pages(key_cols=["id", "name"], col_groups=[["a", "b", "c"], ["d", "e"]])
        ```
    """
    _check_table(x)
    if isinstance(key_cols, str):
        key_cols = [key_cols]
    key = tuple(key_cols)
    groups = []
    for g in col_groups:
        if isinstance(g, str):
            g = [g]
        groups.append(tuple(g))
    if not groups:
        raise ValueError("col_groups needs at least one group")
    _check_cols(x, key)
    for g in groups:
        if not g:
            raise ValueError("a column group cannot be empty")
        _check_cols(x, g)
    if len(set(key)) != len(key):
        raise ValueError("key_cols contains a column twice")
    seen: set = set()
    for g in groups:
        for c in g:
            if c in key:
                raise ValueError("column %r is a key column and cannot be in a column group" % c)
            if c in seen:
                raise ValueError("column %r appears in more than one column group" % c)
            seen.add(c)
    paging = dataclasses.replace(x._spec.paging, alt=AltSpec(key, tuple(groups)))
    return x._replace(paging=paging)


def clin_auto_page(x, group_var: str, when: str = "change", drop: bool = False) -> ClinTable:
    """Let Word choose the page breaks, allowing them only where a group starts.

    The rows of a group are kept on one page when they fit, and the column headers repeat on every
    page. A group longer than a page is divided where Word decides. Can be combined with explicit
    pagination: explicit pages are cut first, then Word flows each of them.

    Args:
        x: The table.
        group_var: The column whose groups must not be split.
        when: ``"change"`` (a group starts where the value changes) or ``"notempty"`` (at every row
            where the column holds a value).
        drop: Hide ``group_var``.

    Returns:
        A new table.

    Raises:
        ClinColumnError: ``group_var`` is not in the data.
        ValueError: ``when`` is not one of the two values.
    """
    _check_table(x)
    _check_cols(x, [group_var])
    _check_when(when)
    spec = x._spec
    hidden = spec.hidden
    if spec.auto_page is not None and spec.auto_page.drop:
        hidden = hidden - {spec.auto_page.group_var}
    if drop:
        hidden = hidden | {group_var}
    return x._replace(auto_page=AutoPageSpec(group_var, when, bool(drop)), hidden=frozenset(hidden))


def clin_column_headers(x, mapping: Optional[Mapping[str, Any]] = None, /, *, merge: Any = True, **headers) -> ClinTable:
    """Set the column header text of named columns.

    Columns not named keep their current header. The header has as many rows as the deepest
    column; a column with fewer levels sits in the bottom rows, with blank cells above it.
    Identical neighbouring cells in a header row are merged into one spanning cell, in the rows
    chosen by ``merge``. A ``"\\n"`` in the text starts a new line in the same cell.

    Args:
        x: The table.
        mapping: Headers for columns whose names are not Python identifiers
            (``{"Visit 1": "Week 0"}``), given positionally.
        merge: Which header rows merge identical neighbouring cells: ``True`` or ``"all"`` (every
            row), ``False`` or ``"none"``, ``"spanners"`` (all but the bottom row), a list of row
            numbers counted from the top starting at 1, a list of negative numbers for rows to
            leave out (``[-3]``), or one ``True``/``False`` per row.
        **headers: Column name = header: a string (one level) or a list of strings (several
            levels, the top one first).

    Returns:
        A new table.

    Raises:
        ClinColumnError: A column is not in the data.
        ValueError: An empty list of levels, or a ``merge`` value that does not fit the header.
        TypeError: A header that is not a string or a list of strings.

    Example:
        ```python
        ct = ct.clin_column_headers(row_label1="", pbo="Placebo\\n(N=86)",
                                    low=["Xanomeline", "Low Dose\\n(N=84)"],
                                    high=["Xanomeline", "High Dose\\n(N=84)"])
        ```
    """
    from .render.grid import validate_merge

    _check_table(x)
    given = _named(mapping, headers)
    _check_cols(x, list(given))
    cells = dict(x._spec.header.cells)
    for col, v in given.items():
        if isinstance(v, str):
            cells[col] = (v,)
        elif isinstance(v, (list, tuple)):
            if not v:
                raise ValueError("header of %r cannot be empty" % col)
            for t in v:
                if not isinstance(t, str):
                    raise TypeError("header text of %r must be strings" % col)
            cells[col] = tuple(v)
        else:
            raise TypeError("header of %r must be a string or a sequence of strings" % col)
    depth = max((len(v) for v in cells.values()), default=1)
    validate_merge(merge, depth)
    return x._replace(header=HeaderSpec(MappingProxyType(cells), merge))


def clin_col_widths(x, mapping: Optional[Mapping[str, float]] = None, /, **widths: float) -> ClinTable:
    """Set column widths as fractions of the table width.

    The table width is the width between the page margins
    ([`clin_default_table_width`][clinify.clin_default_table_width]). Columns not named share what
    is left equally, page by page (with [`clin_alt_pages`][clinify.clin_alt_pages], only the
    columns on that page share it). If the named widths on a page add up to more than 1, a
    ``UserWarning`` is issued and they are scaled to 1. When they add up to less than 1 and no
    column is unnamed, the table is narrower than the page and
    [`clin_table_align`][clinify.clin_table_align] places it. A second call adds to the widths of
    the first.

    Args:
        x: The table.
        mapping: Widths for columns whose names are not Python identifiers, given positionally.
        **widths: Column name = fraction, each greater than 0 and at most 1.

    Returns:
        A new table.

    Raises:
        ClinColumnError: A column is not in the data.
        ValueError: A width outside (0, 1].
    """
    _check_table(x)
    given = _named(mapping, widths)
    _check_cols(x, list(given))
    out = dict(x._spec.widths)
    for col, f in given.items():
        if isinstance(f, bool) or not isinstance(f, (int, float)) or not math.isfinite(f):
            raise TypeError("width of %r must be a number" % col)
        if not (0 < f <= 1):
            raise ValueError("width of %r must be in (0, 1]; got %r" % (col, f))
        out[col] = float(f)
    return x._replace(widths=MappingProxyType(out))


def clin_spanner_rule(x, border: Any = True, rows: Optional[Sequence[int]] = None) -> ClinTable:
    """Draw a rule directly under each spanning cell of the upper header rows.

    A spanner is a merged run of non-blank header cells; the rule runs across exactly the columns
    it covers, on every page. Without this call, every non-blank cell of the upper header rows is
    ruled underneath (the house ``under_spanners`` rule); the rows this call governs are ruled under
    spanners only. The bottom header row is never ruled by it.

    A second call keeps the ``rows`` of the first unless it names them; ``border`` is set again by
    each call.

    Args:
        x: The table.
        border: ``True`` draws the house spanner rule (1 pt solid black); ``False`` draws none,
            which also removes the default under-cell rules in those rows; a
            [`Rule`][clinify.Rule] draws that rule.
        rows: Header row numbers, counted from the top starting at 1. Default: every row above
            the bottom row.

    Returns:
        A new table.

    Raises:
        TypeError: ``border`` is not ``True``, ``False`` or a ``Rule``.
        ValueError: A row number below 1.
    """
    _check_table(x)
    if not (isinstance(border, bool) or isinstance(border, Rule)):
        raise TypeError("border must be True, False or a Rule")
    rws = None
    if rows is not None:
        if isinstance(rows, int):
            rows = [rows]
        rws = tuple(rows)
        for r in rws:
            if isinstance(r, bool) or not isinstance(r, int) or r < 1:
                raise ValueError("rows must be header row numbers >= 1")
    cur = x._spec.spanner_rule
    if cur is not None and rws is None:
        rws = cur.rows  # refines: rows not named keep their earlier value
    # A call that does not name ``border`` sets it back to True; only ``rows`` is refined
    # (confirmed by the R clinify maintainer, answer to Q-1).
    return x._replace(spanner_rule=SpannerRuleSpec(border, rws))


def clin_row_height(
    x,
    body: Optional[float] = None,
    title: Optional[float] = None,
    footnote: Optional[float] = None,
    header: Optional[float] = None,
    header_leading: Optional[float] = None,
    rule: Optional[str] = None,
    unit: Optional[str] = None,
) -> ClinTable:
    """Set row heights ("pitches") and the line spacing inside column header cells.

    An argument left as ``None`` keeps the value an earlier call gave it. Without a pitch, a row is
    as tall as its content. Group label and caption rows take the body pitch.

    Args:
        x: The table.
        body: Height of body rows.
        title: Height of title rows.
        footnote: Height of footnote rows (and footnote page rows).
        header: Height of column header rows.
        header_leading: Distance between the lines of a multi-line column header, as a proportion of
            single spacing (1 = single, 0.8 = closer). Greater than 0 and at most 10. Applies only to
            header cells and has no unit.
        rule: How a pitch is applied, to all four surfaces: ``"atleast"`` (the default when never
            set) lets wrapped text grow a row, ``"exact"`` fixes the height and clips, ``"auto"``
            ignores the pitch.
        unit: Unit of the four pitches: ``"pt"`` (the default when never set), ``"in"``, ``"cm"``
            or ``"mm"``.

    Returns:
        A new table.

    Raises:
        ValueError: A pitch that is not greater than 0, a ``header_leading`` out of range, or an
            unknown ``rule`` or ``unit``.
        TypeError: A value that is not a number.

    Example:
        ```python
        ct = ct.clin_row_height(body=14, rule="exact")
        ```
    """
    _check_table(x)
    cur = x._spec.pitch
    if rule is not None and rule not in ("atleast", "exact", "auto"):
        raise ValueError("unknown row height rule %r: use 'atleast', 'exact' or 'auto'" % (rule,))
    if unit is not None and unit not in _UNITS:
        raise ValueError("unknown unit %r: choose from %s" % (unit, ", ".join(repr(u) for u in _UNITS)))
    eff_unit = unit or cur.unit or "pt"
    factor = _UNITS[eff_unit]
    vals = {}
    for name, v in (("body", body), ("title", title), ("footnote", footnote), ("header", header)):
        if v is not None:
            v = _check_points(v, name)
            if v == 0:
                raise ValueError("%s must be > 0" % name)
            vals[name] = v * factor
    if header_leading is not None:
        if isinstance(header_leading, bool) or not isinstance(header_leading, (int, float)):
            raise TypeError("header_leading must be a number")
        if not (0 < header_leading <= 10):
            raise ValueError("header_leading must be > 0 and <= 10; got %r" % (header_leading,))
        vals["header_leading"] = float(header_leading)
    if rule is not None:
        vals["rule"] = rule
    if unit is not None:
        vals["unit"] = unit
    return x._replace(pitch=dataclasses.replace(cur, **vals))


def clin_header_pad(
    x,
    above: Optional[float] = None,
    below: Optional[float] = None,
    rule_to_body: Optional[float] = None,
    rows: Optional[Sequence[int]] = None,
) -> ClinTable:
    """Set the space around the column header text, and between the header and the body.

    All values are in points. An argument left as ``None`` keeps the value an earlier call gave
    it; calls with different ``rows`` add up, a later call winning for the rows it names.

    Args:
        x: The table.
        above: Space above the text of each selected header row.
        below: Space below the text of each selected header row. For the bottom row this is the
            distance from the column labels to the rule under the header.
        rule_to_body: Space between the rule under the header and the first body row of every
            page.
        rows: Header row numbers for ``above`` and ``below``, counted from the top starting at 1.
            Default: every header row.

    Returns:
        A new table.

    Raises:
        ValueError: A negative space, or a row number below 1.
        TypeError: A value that is not a number.
    """
    _check_table(x)
    above = _check_points(above, "above")
    below = _check_points(below, "below")
    rule_to_body = _check_points(rule_to_body, "rule_to_body")
    rws = None
    if rows is not None:
        if isinstance(rows, int):
            rows = [rows]
        rws = tuple(rows)
        for r in rws:
            if isinstance(r, bool) or not isinstance(r, int) or r < 1:
                raise ValueError("rows must be header row numbers >= 1")
    cur = x._spec.header_pad
    ops = cur.ops
    if above is not None or below is not None:
        ops = ops + ((rws, above, below),)
    rtb = cur.rule_to_body if rule_to_body is None else rule_to_body
    return x._replace(header_pad=HeaderPadSpec(ops, rtb))


def clin_group_pad(x, pad_by: str, size: float = 9, when: str = "change", drop: bool = False) -> ClinTable:
    """Add space above each body row that starts a group.

    The first body row of a page is not padded; it takes ``rule_to_body`` of
    [`clin_header_pad`][clinify.clin_header_pad] instead. A second call replaces the first.

    Args:
        x: The table.
        pad_by: The column that defines the groups.
        size: Extra space in points, added to the row's normal top spacing.
        when: ``"change"`` pads rows where ``pad_by`` differs from the previous row; ``"notempty"``
            pads rows where it holds a value.
        drop: Hide ``pad_by``.

    Returns:
        A new table.

    Raises:
        ClinColumnError: ``pad_by`` is not in the data.
        ValueError: A negative ``size`` or an unknown ``when``.
    """
    _check_table(x)
    _check_cols(x, [pad_by])
    size = _check_points(size, "size", allow_none=False)
    _check_when(when)
    spec = x._spec
    hidden = spec.hidden
    if spec.group_pad is not None and spec.group_pad.drop:
        hidden = hidden - {spec.group_pad.pad_by}
    if drop:
        hidden = hidden | {pad_by}
    return x._replace(group_pad=GroupPadSpec(pad_by, size, when, bool(drop)), hidden=frozenset(hidden))


def clin_table_align(x, align: Literal["left", "center", "right"]) -> ClinTable:
    """Set where the table sits between the page margins.

    Tables are left-aligned unless this is called. Left alignment keeps the columns of a monospaced
    table at fixed positions from the margin. It matters only when the column widths add up to less
    than the table width ([`clin_col_widths`][clinify.clin_col_widths]).

    Args:
        x: The table.
        align: ``"left"``, ``"center"`` or ``"right"``.

    Returns:
        A new table.

    Raises:
        ValueError: Any other value.
    """
    _check_table(x)
    if align not in ("left", "center", "right"):
        raise ValueError("align must be 'left', 'center' or 'right'; got %r" % (align,))
    return x._replace(align=align)


def clin_default_table_width(setup=None) -> float:
    """The default table width in inches: the page width less the left and right margins.

    Column widths given to [`clin_col_widths`][clinify.clin_col_widths] are fractions of it.

    Args:
        setup: The page setup to measure. Default: the current one,
            [`clinify_docx_default()`][clinify.clinify_docx_default].

    Returns:
        The width in inches (9.0 for the default US Letter landscape page with 1 in margins).

    Raises:
        TypeError: ``setup`` is not a [`PageSetup`][clinify.PageSetup].
    """
    from .defaults import PageSetup, clinify_docx_default

    if setup is None:
        setup = clinify_docx_default()
    if not isinstance(setup, PageSetup):
        raise TypeError("setup must be a PageSetup")
    return setup.content_width / 1440


__all__ = [
    "ClinTable", "clintable", "clin_page_by", "clin_group_by", "clin_alt_pages", "clin_auto_page",
    "clin_column_headers", "clin_col_widths", "clin_spanner_rule", "clin_row_height", "clin_header_pad",
    "clin_group_pad", "clin_table_align", "clin_default_table_width",
]
