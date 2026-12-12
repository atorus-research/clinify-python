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
    """An immutable clinical table specification.  Every ``clin_*`` call returns a new one."""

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
        return self._spec

    @property
    def data(self) -> Any:
        """The data frame the table was built from (not a copy)."""
        return self._spec.data.frame()

    def pages(self):
        """The page plan (03 §3.4), for inspection and tests."""
        if self._plan_cache is None:
            from .paging import plan_pages

            object.__setattr__(self, "_plan_cache", plan_pages(self._spec))
        return self._plan_cache

    def displayed_columns(self) -> tuple[str, ...]:
        from .paging import displayed_columns

        return displayed_columns(self._spec)

    def header_depth(self) -> int:
        from .render.grid import header_depth

        return header_depth(self._spec)

    def __repr__(self) -> str:
        return "<ClinTable: %d rows, %d displayed columns, header depth %d, %d planned pages>" % (
            self._spec.data.n_rows, len(self.displayed_columns()), self.header_depth(), len(self.pages()),
        )

    def to_html(self, pages: Optional[Sequence[int]] = None) -> str:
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
    """Create a clinical table from a pandas or polars DataFrame (or numpy structured array)."""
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
    """Start a new page where ``page_by`` changes, or after every ``max_rows`` rows."""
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
    """Start a fresh page, with a group label, where ``group_by`` changes; optional caption."""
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
    """Print each row page once per column group, with the key columns first."""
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
    """Let Word choose page breaks, only before rows that start a group of ``group_var``."""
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
    """Set header text of named columns; a sequence gives several levels, top first."""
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
    """Set column widths as fractions of the default table width; merges with earlier widths."""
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
    """Draw a rule directly under each spanner of the given header rows."""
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
    """Set row pitches of body, titles, footnotes and header, and the leading within header cells."""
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
    """Set the space above/below header rows and between the header rule and the body."""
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
    """Add ``size`` points above each body row where ``pad_by`` changes (or is not empty)."""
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
    """Where the table sits between the page margins."""
    _check_table(x)
    if align not in ("left", "center", "right"):
        raise ValueError("align must be 'left', 'center' or 'right'; got %r" % (align,))
    return x._replace(align=align)


def clin_default_table_width(setup=None) -> float:
    """Default table width in inches: page width minus left and right margins."""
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
