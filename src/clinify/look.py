"""Appearance values and functions (spec 02).

``Look`` bundles text and cell formatting, ``Rule`` is a horizontal ruled line and
``HouseStyle`` carries a company's or study's conventions.  The functions
``clin_part_style``, ``clin_column_style``, ``clin_row_style``, ``clin_rules`` and
``clin_house_style`` attach them to a table or document.
"""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal, Mapping, Optional, Sequence

_HEX = re.compile(r"^#?[0-9A-Fa-f]{6}$")

ALIGNS = ("left", "center", "right", "justify")
VALIGNS = ("top", "middle", "bottom")
RULE_STYLES = ("solid", "double", "dotted", "dashed")
PARTS = ("table", "header", "body", "group_label", "caption", "titles", "footnotes", "footnote_page")
KEYED_PARTS = ("header", "titles", "footnotes", "footnote_page")
TEXT_PARTS = ("titles", "footnotes", "footnote_page")
RULE_POSITIONS = (
    "above_header",
    "under_header",
    "under_spanners",
    "under_group_label",
    "end_of_body",
    "above_caption",
    "above_footnotes",
    "above_footnote_page",
    "under_titles",
)
DOC_RULE_POSITIONS = ("above_footnotes", "above_footnote_page", "under_titles")


def _norm_color(value: str, what: str) -> str:
    if not isinstance(value, str) or not _HEX.match(value):
        raise ValueError("%s must be six hex digits such as '#1F2A3B'; got %r" % (what, value))
    return "#" + value.lstrip("#").upper()


class _Unset:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return "UNSET"

    def __bool__(self) -> bool:
        return False


UNSET: Any = _Unset()
Unset = _Unset


@dataclass(frozen=True)
class Look:
    """Text and cell formatting; ``None`` fields are taken from the level below (02 §2.5)."""

    font: Optional[str] = None
    size: Optional[float] = None
    bold: Optional[bool] = None
    italic: Optional[bool] = None
    underline: Optional[bool] = None
    color: Optional[str] = None
    fill: Optional[str] = None
    align: Optional[Literal["left", "center", "right", "justify"]] = None
    valign: Optional[Literal["top", "middle", "bottom"]] = None
    indent: Optional[float] = None
    space_above: Optional[float] = None
    space_below: Optional[float] = None
    space_left: Optional[float] = None
    space_right: Optional[float] = None
    wrap: Optional[bool] = None

    def __post_init__(self):
        if self.font is not None and (not isinstance(self.font, str) or not self.font.strip()):
            raise ValueError("font must be a non-empty string")
        if self.size is not None:
            if isinstance(self.size, bool) or not isinstance(self.size, (int, float)):
                raise TypeError("size must be a number of points")
            if self.size <= 0 or round(self.size * 2) != self.size * 2:
                raise ValueError("size must be > 0 and a multiple of 0.5 points; got %r" % self.size)
        for name in ("bold", "italic", "underline", "wrap"):
            v = getattr(self, name)
            if v is not None and not isinstance(v, bool):
                raise TypeError("%s must be True, False or None" % name)
        for name in ("color", "fill"):
            v = getattr(self, name)
            if v is not None:
                object.__setattr__(self, name, _norm_color(v, name))
        if self.align is not None and self.align not in ALIGNS:
            raise ValueError("align must be one of %s; got %r" % (ALIGNS, self.align))
        if self.valign is not None and self.valign not in VALIGNS:
            raise ValueError("valign must be one of %s; got %r" % (VALIGNS, self.valign))
        for name in ("indent", "space_above", "space_below", "space_left", "space_right"):
            v = getattr(self, name)
            if v is not None:
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise TypeError("%s must be a number of points" % name)
                if v < 0:
                    raise ValueError("%s must be >= 0; got %r" % (name, v))

    def merged_over(self, lower: "Look") -> "Look":
        """Fields set here win; unset ones come from ``lower``."""
        if lower is None:
            return self
        vals = {}
        for f in _LOOK_FIELDS:
            v = getattr(self, f)
            vals[f] = getattr(lower, f) if v is None else v
        return Look(**vals)

    def is_empty(self) -> bool:
        return all(getattr(self, f) is None for f in _LOOK_FIELDS)


_LOOK_FIELDS = tuple(f.name for f in dataclasses.fields(Look))
EMPTY_LOOK = Look()


@dataclass(frozen=True)
class Rule:
    """A horizontal ruled line (02 §2.1)."""

    width: float = 1.0
    color: str = "#000000"
    style: Literal["solid", "double", "dotted", "dashed"] = "solid"

    def __post_init__(self):
        if isinstance(self.width, bool) or not isinstance(self.width, (int, float)):
            raise TypeError("width must be a number of points")
        if not (0.25 <= self.width <= 12):
            raise ValueError("width must be between 0.25 and 12 points; got %r" % self.width)
        object.__setattr__(self, "width", round(self.width * 8) / 8)
        object.__setattr__(self, "color", _norm_color(self.color, "color"))
        if self.style not in RULE_STYLES:
            raise ValueError("style must be one of %s; got %r" % (RULE_STYLES, self.style))


def _check_rule(v: Any, what: str):
    if v is None or isinstance(v, Rule):
        return v
    raise TypeError("%s must be a Rule or None; got %r" % (what, v))


def _check_part_value(part: str, v: Any):
    """Validate a part's value: a Look, or for keyed parts a mapping of int -> Look."""
    if isinstance(v, Look):
        return v
    if part in KEYED_PARTS and isinstance(v, Mapping):
        out = {}
        for k, lk in v.items():
            if isinstance(k, bool) or not isinstance(k, int) or k < 1:
                raise ValueError("%s keys must be integers >= 1; got %r" % (part, k))
            if not isinstance(lk, Look):
                raise TypeError("%s[%r] must be a Look" % (part, k))
            out[k] = lk
        return MappingProxyType(out)
    if part in KEYED_PARTS:
        raise TypeError("%s must be a Look or a mapping of int to Look" % part)
    raise TypeError("%s must be a Look" % part)


@dataclass(frozen=True)
class PartStyle:
    """Look of one part: ``whole`` for every cell, ``keyed`` per header level or line (03 §3.3)."""

    whole: Look = EMPTY_LOOK
    keyed: Mapping[int, Look] = field(default_factory=lambda: MappingProxyType({}))

    def refine(self, value: Any) -> "PartStyle":
        if isinstance(value, Look):
            return PartStyle(value.merged_over(self.whole), self.keyed)
        keyed = dict(self.keyed)
        for k, lk in value.items():
            keyed[k] = lk.merged_over(keyed.get(k, EMPTY_LOOK))
        return PartStyle(self.whole, MappingProxyType(keyed))

    @staticmethod
    def of(value: Any) -> "PartStyle":
        return PartStyle().refine(value)


def refine_parts(current: Mapping[str, PartStyle], given: Mapping[str, Any], reset: bool) -> Mapping[str, PartStyle]:
    out = dict(current)
    for part, v in given.items():
        v = _check_part_value(part, v)
        if reset or part not in out:
            out[part] = PartStyle.of(v)
        else:
            out[part] = out[part].refine(v)
    return MappingProxyType(out)


@dataclass(frozen=True)
class HouseStyle:
    """A company's or study's conventions (02 §2.4)."""

    parts: Mapping[str, Any] = field(default_factory=dict)
    columns: Mapping[str, Look] = field(default_factory=dict)
    rules: Mapping[str, Optional[Rule]] = field(default_factory=dict)

    def __post_init__(self):
        parts = {}
        for p, v in dict(self.parts).items():
            if p not in PARTS:
                raise ValueError("unknown part %r; parts are %s" % (p, PARTS))
            parts[p] = v if isinstance(v, PartStyle) else PartStyle.of(_check_part_value(p, v))
        cols = {}
        for c, v in dict(self.columns).items():
            if not isinstance(v, Look):
                raise TypeError("HouseStyle.columns[%r] must be a Look" % c)
            cols[c] = v
        rules = {}
        for pos, v in dict(self.rules).items():
            if pos not in RULE_POSITIONS:
                raise ValueError("unknown rule position %r; positions are %s" % (pos, RULE_POSITIONS))
            rules[pos] = _check_rule(v, pos)
        object.__setattr__(self, "parts", MappingProxyType(parts))
        object.__setattr__(self, "columns", MappingProxyType(cols))
        object.__setattr__(self, "rules", MappingProxyType(rules))

    def with_parts(self, **parts) -> "HouseStyle":
        return dataclasses.replace(self, parts=refine_parts(self.parts, parts, reset=False))

    def with_columns(self, mapping: Optional[Mapping[str, Look]] = None, /, **columns) -> "HouseStyle":
        given = dict(mapping or {})
        given.update(columns)
        cols = dict(self.columns)
        for c, v in given.items():
            if not isinstance(v, Look):
                raise TypeError("column %r must be given a Look" % c)
            cols[c] = v.merged_over(cols.get(c, EMPTY_LOOK))
        return dataclasses.replace(self, columns=cols)

    def with_rules(self, **positions) -> "HouseStyle":
        rules = dict(self.rules)
        for pos, v in positions.items():
            if pos not in RULE_POSITIONS:
                raise ValueError("unknown rule position %r" % pos)
            rules[pos] = _check_rule(v, pos)
        return dataclasses.replace(self, rules=rules)


@dataclass(frozen=True)
class RowStyle:
    by: str
    style: Any  # Look or Mapping[Any, Look]
    columns: Optional[tuple[str, ...]]


# ---------------------------------------------------------------------------
# functions (02 §2.3)


def _table_or_doc(x):
    from .doc import ClinDoc
    from .table import ClinTable

    if isinstance(x, ClinTable):
        return "table"
    if isinstance(x, ClinDoc):
        return "doc"
    raise TypeError("x must be a ClinTable or ClinDoc; got %s" % type(x).__name__)


def clin_part_style(
    x,
    *,
    table: Optional[Look] = None,
    header: Any = None,
    body: Optional[Look] = None,
    group_label: Optional[Look] = None,
    caption: Optional[Look] = None,
    titles: Any = None,
    footnotes: Any = None,
    footnote_page: Any = None,
    reset: bool = False,
):
    """Set the look of whole parts of the output; a second call refines the first."""
    kind = _table_or_doc(x)
    given = {
        k: v
        for k, v in dict(
            table=table, header=header, body=body, group_label=group_label, caption=caption,
            titles=titles, footnotes=footnotes, footnote_page=footnote_page,
        ).items()
        if v is not None
    }
    if kind == "doc":
        bad = [k for k in given if k not in TEXT_PARTS]
        if bad:
            raise ValueError("a ClinDoc accepts only titles, footnotes and footnote_page; got %s" % bad)
    return x._replace(part_styles=refine_parts(x._spec.part_styles, given, bool(reset)))


def _column_args(x, mapping, columns, what: str) -> dict:
    given = dict(mapping or {})
    given.update(columns)
    names = x._spec.data.names
    bad = [c for c in given if c not in names]
    if bad:
        from .errors import ClinColumnError

        raise ClinColumnError(bad, names)
    return given


def clin_column_style(x, mapping: Optional[Mapping[str, Look]] = None, /, *, apply_to: str = "body", **columns: Look):
    """Set the look of named columns' body cells, column labels, or both."""
    from .table import ClinTable

    if not isinstance(x, ClinTable):
        raise TypeError("x must be a ClinTable")
    if apply_to not in ("body", "header", "both"):
        raise ValueError("apply_to must be 'body', 'header' or 'both'; got %r" % (apply_to,))
    given = _column_args(x, mapping, columns, "column style")
    targets = ("body", "header") if apply_to == "both" else (apply_to,)
    styles = dict(x._spec.column_styles)
    for col, lk in given.items():
        if not isinstance(lk, Look):
            raise TypeError("column %r must be given a Look" % col)
        for t in targets:
            styles[(col, t)] = lk.merged_over(styles.get((col, t), EMPTY_LOOK))
    return x._replace(column_styles=MappingProxyType(styles))


def clin_row_style(x, by: str, style: Any, *, columns: Optional[Sequence[str]] = None, drop: bool = False):
    """Set the look of body rows chosen by a variable in the data."""
    from .errors import ClinColumnError
    from .table import ClinTable

    if not isinstance(x, ClinTable):
        raise TypeError("x must be a ClinTable")
    names = x._spec.data.names
    if not isinstance(by, str):
        raise TypeError("by must be a column name")
    if by not in names:
        raise ClinColumnError(by, names)
    if isinstance(style, Look):
        st: Any = style
    elif isinstance(style, Mapping):
        for k, v in style.items():
            if not isinstance(v, Look):
                raise TypeError("style[%r] must be a Look" % (k,))
        st = MappingProxyType(dict(style))
    else:
        raise TypeError("style must be a Look or a mapping of values to Looks")
    cols = None
    if columns is not None:
        if isinstance(columns, str):
            columns = [columns]
        cols = tuple(columns)
        bad = [c for c in cols if c not in names]
        if bad:
            raise ClinColumnError(bad, names)
    spec = x._spec
    hidden = spec.hidden | {by} if drop else spec.hidden
    return x._replace(row_styles=spec.row_styles + (RowStyle(by, st, cols),), hidden=frozenset(hidden))


def clin_rules(
    x,
    *,
    above_header: Any = UNSET,
    under_header: Any = UNSET,
    under_spanners: Any = UNSET,
    under_group_label: Any = UNSET,
    end_of_body: Any = UNSET,
    above_caption: Any = UNSET,
    above_footnotes: Any = UNSET,
    above_footnote_page: Any = UNSET,
    under_titles: Any = UNSET,
):
    """Set the rules of the output by position; ``None`` removes a rule."""
    kind = _table_or_doc(x)
    given = {
        k: v
        for k, v in dict(
            above_header=above_header, under_header=under_header, under_spanners=under_spanners,
            under_group_label=under_group_label, end_of_body=end_of_body, above_caption=above_caption,
            above_footnotes=above_footnotes, above_footnote_page=above_footnote_page,
            under_titles=under_titles,
        ).items()
        if v is not UNSET
    }
    if kind == "doc":
        bad = [k for k in given if k not in DOC_RULE_POSITIONS]
        if bad:
            raise ValueError("a ClinDoc accepts only %s; got %s" % (DOC_RULE_POSITIONS, bad))
    rules = dict(x._spec.rules)
    for k, v in given.items():
        rules[k] = _check_rule(v, k)
    return x._replace(rules=MappingProxyType(rules))


def clin_house_style(x, style: HouseStyle):
    """Replace the house-style layer of one table or document."""
    _table_or_doc(x)
    if not isinstance(style, HouseStyle):
        raise TypeError("style must be a HouseStyle")
    return x._replace(house=style)


__all__ = [
    "Look", "Rule", "HouseStyle", "UNSET", "clin_part_style", "clin_column_style",
    "clin_row_style", "clin_rules", "clin_house_style",
]
