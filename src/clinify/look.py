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
"""Marker for "not given" in [`clin_rules`][clinify.clin_rules]: a position left ``UNSET`` keeps its
rule, while ``None`` removes it. It is false in a boolean context."""
Unset = _Unset


@dataclass(frozen=True)
class Look:
    """A bundle of text and cell formatting.

    Every field is optional: ``None`` means "not set here", and the value is taken from the level
    below (see *Which instruction wins* in the Appearance guide). Values are checked when the look
    is created.

    Attributes:
        font: Font family name, for example ``"Courier New"``.
        size: Font size in points, a multiple of 0.5.
        bold: Bold text.
        italic: Italic text.
        underline: Single underline.
        color: Text colour, six hex digits (``"#1F3864"`` or ``"1F3864"``).
        fill: Cell background colour, six hex digits.
        align: ``"left"``, ``"center"``, ``"right"`` or ``"justify"``.
        valign: ``"top"``, ``"middle"`` or ``"bottom"``.
        indent: Left indent of the text inside the cell, in points.
        space_above: Space between the cell's top edge and the text, in points.
        space_below: Space between the text and the cell's bottom edge, in points.
        space_left: Inner margin at the left of the cell, in points.
        space_right: Inner margin at the right of the cell, in points.
        wrap: ``False`` keeps the text on one line.

    Raises:
        ValueError: A size that is not a positive multiple of 0.5, a colour that is not six hex
            digits, an unknown alignment, a negative space or an empty font name.
        TypeError: A value of the wrong type.

    Example:
        ```python
        centred = Look(align="center")
        Look(font="Arial", size=8, bold=True, fill="#F2F2F2")
        ```
    """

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
        """Combine two looks: fields set here win, unset ones come from ``lower``.

        Args:
            lower: The look underneath (``None`` returns this look).

        Returns:
            A new look.
        """
        if lower is None:
            return self
        vals = {}
        for f in _LOOK_FIELDS:
            v = getattr(self, f)
            vals[f] = getattr(lower, f) if v is None else v
        return Look(**vals)

    def is_empty(self) -> bool:
        """True when no field is set."""
        return all(getattr(self, f) is None for f in _LOOK_FIELDS)


_LOOK_FIELDS = tuple(f.name for f in dataclasses.fields(Look))
EMPTY_LOOK = Look()


@dataclass(frozen=True)
class Rule:
    """A horizontal ruled line, for [`clin_rules`][clinify.clin_rules] and
    [`clin_spanner_rule`][clinify.clin_spanner_rule].

    Attributes:
        width: Thickness in points, from 0.25 to 12, rounded to the nearest 1/8 pt.
        color: Six hex digits, with or without ``#``.
        style: ``"solid"``, ``"double"``, ``"dotted"`` or ``"dashed"``.

    Raises:
        ValueError: A width out of range, a bad colour or an unknown style.

    Example:
        ```python
        Rule(0.5)                           # 0.5 pt solid black
        Rule(1, "#000000", "double")
        ```
    """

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
    """A company's or a study's formatting conventions, kept in one value.

    Register one with ``clinify.options.set(house_style=...)`` so that every table created
    afterwards starts from it, or set it on one table or document with
    [`clin_house_style`][clinify.clin_house_style]. What it sets replaces the library's own choice;
    what it leaves out stays as the library has it. Build one up with the ``with_*`` methods.

    Attributes:
        parts: Looks by part (``table``, ``header``, ``body``, ``group_label``, ``caption``,
            ``titles``, ``footnotes``, ``footnote_page``), as for
            [`clin_part_style`][clinify.clin_part_style].
        columns: Looks for the body cells of columns with these names, in any table that has them
            (names not in a table's data are ignored).
        rules: Rules by position, as for [`clin_rules`][clinify.clin_rules]; ``None`` for no rule.

    Raises:
        ValueError: An unknown part or rule position.
        TypeError: A value that is not a ``Look`` or ``Rule``.

    Example:
        ```python
        house = (HouseStyle()
                 .with_parts(table=Look(font="Arial", size=8))
                 .with_columns(AESEV=Look(align="center"))
                 .with_rules(end_of_body=Rule(0.75)))
        clinify.options.set(house_style=house)
        ```
    """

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
        """A copy with part looks refined, field by field, as by [`clin_part_style`][clinify.clin_part_style].

        Args:
            **parts: Part name = a ``Look``, or (for ``header`` and the text parts) a mapping of
                level or line number to ``Look``.
        """
        return dataclasses.replace(self, parts=refine_parts(self.parts, parts, reset=False))

    def with_columns(self, mapping: Optional[Mapping[str, Look]] = None, /, **columns) -> "HouseStyle":
        """A copy with column looks refined, field by field.

        Args:
            mapping: Looks for column names that are not Python identifiers, given positionally.
            **columns: Column name = ``Look``.
        """
        given = dict(mapping or {})
        given.update(columns)
        cols = dict(self.columns)
        for c, v in given.items():
            if not isinstance(v, Look):
                raise TypeError("column %r must be given a Look" % c)
            cols[c] = v.merged_over(cols.get(c, EMPTY_LOOK))
        return dataclasses.replace(self, columns=cols)

    def with_rules(self, **positions) -> "HouseStyle":
        """A copy with rules set by position (see [`clin_rules`][clinify.clin_rules]).

        Args:
            **positions: Position = ``Rule``, or ``None`` for no rule.
        """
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
    """Set the look of whole parts of the output.

    Parts are ``table`` (every table cell), ``header``, ``body``, ``group_label``, ``caption``,
    ``titles``, ``footnotes`` and ``footnote_page``. A plain ``Look`` applies to the whole part; a
    mapping (for ``header`` and the three text parts) applies to header levels or lines, over the
    part's own look. A second call refines the first, field by field. A level or line number that
    does not exist when the document is written is ignored with a ``UserWarning``.

    Args:
        x: A [`ClinTable`][clinify.ClinTable], or a [`ClinDoc`][clinify.ClinDoc] (``titles``,
            ``footnotes`` and ``footnote_page`` only).
        table: Look of every cell of the table: header, body, group label and caption.
        header: Look of the column header cells, or a mapping of header level (1 = top) to look.
        body: Look of the data rows.
        group_label: Look of the group label row.
        caption: Look of the caption row.
        titles: Look of the title lines, or a mapping of line number (1 = first) to look.
        footnotes: Look of the footnote lines, or a mapping of line number to look.
        footnote_page: Look of the footnote page lines, or a mapping of line number to look.
        reset: Replace the named parts' looks instead of refining them.

    Returns:
        A new table or document.

    Raises:
        ValueError: A table part given for a document, or a bad level or line key.
        TypeError: ``x`` is not a table or document, or a value is not a ``Look``.

    Example:
        ```python
        ct = ct.clin_part_style(header=Look(align="center"), footnotes={2: Look(italic=True)})
        ```
    """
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
    """Set the look of named columns.

    A column style wins over part styles. A second call refines the first, per column and field by
    field. A column that is not on a given page (with [`clin_alt_pages`][clinify.clin_alt_pages])
    has no cells there. Upper header cells belong to several columns and are styled by level with
    [`clin_part_style(header={...})`][clinify.clin_part_style].

    Args:
        x: The table.
        mapping: Looks for column names that are not Python identifiers, given positionally.
        apply_to: ``"body"`` (the column's body cells), ``"header"`` (its label in the bottom
            header row) or ``"both"``.
        **columns: Column name = ``Look``.

    Returns:
        A new table.

    Raises:
        ClinColumnError: A column is not in the data.
        ValueError: An unknown ``apply_to``.
        TypeError: ``x`` is not a table, or a value is not a ``Look``.
    """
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
    """Set the look of body rows chosen by a variable in the data.

    Because rows are chosen by their data, a style follows its row to whatever page it lands on. A
    row style wins over part and column styles. Several calls combine; where two set the same field
    of the same cell, the later call wins.

    Args:
        x: The table.
        by: A column of the data.
        style: A ``Look`` for every row where ``by`` holds a value (not missing and not empty), or a
            mapping of value to ``Look``: a row whose ``by`` value equals a key gets that look.
        columns: Limit the look to these displayed columns. Default: all of them.
        drop: Hide ``by``.

    Returns:
        A new table.

    Raises:
        ClinColumnError: ``by`` or a name in ``columns`` is not in the data.
        TypeError: ``x`` is not a table, or ``style`` is not a ``Look`` or a mapping of looks.

    Example:
        ```python
        ct = ct.clin_row_style("rowtype", {"category": Look(bold=True)}, drop=True)
        ```
    """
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
    """Set the horizontal rules of the output by position.

    A position left [`UNSET`][clinify.UNSET] keeps its rule; ``None`` removes it; a
    [`Rule`][clinify.Rule] sets it. Defaults are those of the house style.

    Args:
        x: A [`ClinTable`][clinify.ClinTable], or a [`ClinDoc`][clinify.ClinDoc] (the last three
            positions only).
        above_header: Top edge of the column header (not drawn when a group label is present).
            Default 1 pt grey ``#666666``.
        under_header: Under the bottom header row, across the table. Default 1 pt grey ``#666666``.
        under_spanners: Under the non-blank cells of the upper header rows (see
            [`clin_spanner_rule`][clinify.clin_spanner_rule]). Default 1 pt black.
        under_group_label: Under the group label row. Default 1 pt black.
        end_of_body: Under the last body row of each page. Default none.
        above_caption: Above the caption row, on pages with a caption; when both this and
            ``end_of_body`` are set, one rule is drawn there. Default none.
        above_footnotes: Above the footnotes in the page footer. Default 1 pt black.
        above_footnote_page: Above the text of the footnote page. Default 1 pt black.
        under_titles: Under the titles. Default none.

    Returns:
        A new table or document.

    Raises:
        ValueError: A table position given for a document.
        TypeError: ``x`` is not a table or document, or a value is not a ``Rule`` or ``None``.

    Example:
        ```python
        ct = ct.clin_rules(end_of_body=Rule(0.5), above_header=None)
        ```
    """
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
    """Replace the house style of one table or document.

    Normally the house style comes from the option ``house_style`` when the table is created, and
    this function is not needed.

    Args:
        x: A [`ClinTable`][clinify.ClinTable] or [`ClinDoc`][clinify.ClinDoc].
        style: The [`HouseStyle`][clinify.HouseStyle].

    Returns:
        A new table or document.

    Raises:
        TypeError: ``x`` is not a table or document, or ``style`` is not a ``HouseStyle``.
    """
    _table_or_doc(x)
    if not isinstance(style, HouseStyle):
        raise TypeError("style must be a HouseStyle")
    return x._replace(house=style)


__all__ = [
    "Look", "Rule", "HouseStyle", "UNSET", "clin_part_style", "clin_column_style",
    "clin_row_style", "clin_rules", "clin_house_style",
]
