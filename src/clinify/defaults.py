"""House-style defaults, page setup and the option registry (spec 01 §6, 02 §2.6)."""

from __future__ import annotations

import contextlib
import contextvars
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Callable, Iterator, Literal

from .look import EMPTY_LOOK, HouseStyle, Look, PartStyle, Rule

# ---------------------------------------------------------------------------
# page setup

_MAX_TWIPS = 31680  # Word's limit for margins ([MS-OI29500] 2.1.218)


@dataclass(frozen=True)
class PageSetup:
    """Page size, orientation, margins and header and footer distances, in twips.

    A twip is 1/20 of a point; 1440 make an inch. The defaults are US Letter, landscape, with Word's
    default 1 in margins and 0.5 in header and footer distances. ``width`` and ``height`` are those
    of the page as laid out, so in landscape ``width`` is the long edge. Set the page used for
    writing with ``clinify.options.set(docx=PageSetup(...))``.

    Attributes:
        width: Page width.
        height: Page height.
        orientation: ``"landscape"`` or ``"portrait"``.
        margin_top: Top margin.
        margin_bottom: Bottom margin.
        margin_left: Left margin.
        margin_right: Right margin.
        header: Distance from the top edge of the page to the titles.
        footer: Distance from the bottom edge of the page to the footnotes.

    Raises:
        ValueError: An unknown orientation, a non-positive size, a margin outside 0-31680 twips, or
            margins that leave no room.
        TypeError: A value that is not a whole number.

    Example:
        ```python
        PageSetup.a4()
        PageSetup.from_inches(width=11, height=8.5, margin_left=0.75, margin_right=0.75)
        ```
    """

    width: int = 15840
    height: int = 12240
    orientation: Literal["landscape", "portrait"] = "landscape"
    margin_top: int = 1440
    margin_bottom: int = 1440
    margin_left: int = 1440
    margin_right: int = 1440
    header: int = 720
    footer: int = 720

    def __post_init__(self):
        if self.orientation not in ("landscape", "portrait"):
            raise ValueError("orientation must be 'landscape' or 'portrait'")
        for name in ("width", "height", "margin_top", "margin_bottom", "margin_left", "margin_right", "header", "footer"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, int):
                if isinstance(v, float) and v.is_integer():
                    object.__setattr__(self, name, int(v))
                    continue
                raise TypeError("%s must be a whole number of twips" % name)
        for name in ("width", "height"):
            if getattr(self, name) <= 0:
                raise ValueError("%s must be positive" % name)
        for name in ("margin_top", "margin_bottom", "margin_left", "margin_right", "header", "footer"):
            v = getattr(self, name)
            if v < 0 or v > _MAX_TWIPS:
                raise ValueError("%s must be between 0 and %d twips" % (name, _MAX_TWIPS))
        if self.content_width <= 0:
            raise ValueError("left and right margins leave no room for content")

    @property
    def content_width(self) -> int:
        """Width between the margins in twips: the default table width."""
        return self.width - self.margin_left - self.margin_right

    @classmethod
    def from_inches(cls, **kw) -> "PageSetup":
        """Make a page setup from lengths in inches (``orientation`` as text); others keep their defaults."""
        conv = {}
        for k, v in kw.items():
            conv[k] = v if k == "orientation" else int(round(v * 1440))
        return cls(**conv)

    @classmethod
    def letter(cls, orientation: str = "landscape") -> "PageSetup":
        """US Letter (8.5 x 11 in) with the default margins."""
        w, h = (15840, 12240) if orientation == "landscape" else (12240, 15840)
        return cls(width=w, height=h, orientation=orientation)

    @classmethod
    def a4(cls, orientation: str = "landscape") -> "PageSetup":
        """A4 (16838 x 11906 twips in landscape) with the default margins."""
        w, h = (16838, 11906) if orientation == "landscape" else (11906, 16838)
        return cls(width=w, height=h, orientation=orientation)


# ---------------------------------------------------------------------------
# calibration constants (05 §5.9) -- adjust only here

BODY_ROW_EXTRA = 4  # twips of paragraph space after body rows
HEADER_OUTER = 9.0  # pt
HEADER_INNER = 5.0  # pt
LABEL_ABOVE = 9.0  # pt
CAPTION_PAD = 5.0  # pt
CELL_LR = 5.0  # pt
RULE_GREY = "#666666"
DEFAULT_ROWS_ALT = 20  # rows per page with clin_alt_pages and no clin_page_by (04 §4.3)

# ---------------------------------------------------------------------------
# the library's house style (02 §2.6)

BASE_LOOK = Look(
    font="Courier New", size=9, bold=False, italic=False, underline=False, color="#000000",
    align="left", valign="top", indent=0, space_left=CELL_LR, space_right=CELL_LR, wrap=True,
)

LIBRARY_HOUSE_STYLE = HouseStyle(
    parts={
        "table": Look(font="Courier New", size=9, align="left"),
        "header": Look(valign="bottom"),
        "body": Look(valign="middle"),
        "group_label": Look(align="left", valign="middle"),
        "caption": Look(align="left", valign="middle"),
        "titles": Look(font="Courier New", size=9),
        "footnotes": Look(font="Courier New", size=9, align="left"),
        "footnote_page": Look(font="Courier New", size=9, align="left"),
    },
    rules={
        "above_header": Rule(1, RULE_GREY),
        "under_header": Rule(1, RULE_GREY),
        "under_spanners": Rule(1),
        "under_group_label": Rule(1),
        "end_of_body": None,
        "above_caption": None,
        "above_footnotes": Rule(1),
        "above_footnote_page": Rule(1),
        "under_titles": None,
    },
)

# ---------------------------------------------------------------------------
# surface defaults (level 3 of 02 §2.5)

_SURFACE_PARTS = {
    "titles": ("titles",),
    "footnotes": ("footnotes", "footnote_page"),
    "table": ("table", "header", "body"),
    "caption": ("caption",),
    "grouplabel": ("group_label",),
}

# The library's own surface looks.  The visible values live in the house style; the
# surface layer is where a team's own default functions put theirs.  The alignment of
# one-element title lines (centred) and of split lines is applied per line (titles.py).
_LIBRARY_SURFACE = {p: EMPTY_LOOK for parts in _SURFACE_PARTS.values() for p in parts}


def _apply_surface(x, surface: str):
    from .doc import ClinDoc
    from .table import ClinTable

    if not isinstance(x, (ClinTable, ClinDoc)):
        raise TypeError("x must be a ClinTable")
    parts = _SURFACE_PARTS[surface]
    surf = dict(x._spec.surface_styles)
    styles = dict(x._spec.part_styles)
    for p in parts:
        if isinstance(x, ClinDoc) and p not in ("titles", "footnotes", "footnote_page"):
            continue
        surf[p] = PartStyle(_LIBRARY_SURFACE[p])
        # A default also clears that surface's part styles; column and row styles, rules and
        # spacing are kept (scope confirmed by the R clinify maintainer, answer to Q-6).
        styles.pop(p, None)
    return x._replace(surface_styles=MappingProxyType(surf), part_styles=MappingProxyType(styles))


def clinify_titles_default(x, **kwargs):
    """Apply the library's look for titles (single-part lines centred).

    Called by [`clintable`][clinify.clintable] when a table is created (or the function registered
    in its place with ``clinify.options.set(titles=...)``). Calling it later resets the surface: its
    look returns to the default and any [`clin_part_style`][clinify.clin_part_style] given to ``titles``
    is removed. Column and row styles, rules and spacing are kept.

    Args:
        x: The table (or document).
        **kwargs: Accepted and ignored, as in R.

    Returns:
        A new table (or document).
    """
    return _apply_surface(x, "titles")


def clinify_footnotes_default(x, **kwargs):
    """Apply the library's look for footnotes and the footnote page (left-aligned).

    Called by [`clintable`][clinify.clintable] when a table is created (or the function registered
    in its place with ``clinify.options.set(footnotes=...)``). Calling it later resets the surface: its
    look returns to the default and any [`clin_part_style`][clinify.clin_part_style] given to ``footnotes`` and ``footnote_page``
    is removed. Column and row styles, rules and spacing are kept.

    Args:
        x: The table (or document).
        **kwargs: Accepted and ignored, as in R.

    Returns:
        A new table (or document).
    """
    return _apply_surface(x, "footnotes")


def clinify_table_default(x, **kwargs):
    """Apply the library's look for the table (header and body).

    Called by [`clintable`][clinify.clintable] when a table is created (or the function registered
    in its place with ``clinify.options.set(table=...)``). Calling it later resets the surface: its
    look returns to the default and any [`clin_part_style`][clinify.clin_part_style] given to ``table``, ``header`` and ``body``
    is removed. Column and row styles, rules and spacing are kept.

    Args:
        x: The table (or document).
        **kwargs: Accepted and ignored, as in R.

    Returns:
        A new table (or document).
    """
    return _apply_surface(x, "table")


def clinify_caption_default(x, **kwargs):
    """Apply the library's look for captions.

    Called by [`clintable`][clinify.clintable] when a table is created (or the function registered
    in its place with ``clinify.options.set(caption=...)``). Calling it later resets the surface: its
    look returns to the default and any [`clin_part_style`][clinify.clin_part_style] given to ``caption``
    is removed. Column and row styles, rules and spacing are kept.

    Args:
        x: The table (or document).
        **kwargs: Accepted and ignored, as in R.

    Returns:
        A new table (or document).
    """
    return _apply_surface(x, "caption")


def clinify_grouplabel_default(x, **kwargs):
    """Apply the library's look for group labels.

    Called by [`clintable`][clinify.clintable] when a table is created (or the function registered
    in its place with ``clinify.options.set(grouplabel=...)``). Calling it later resets the surface: its
    look returns to the default and any [`clin_part_style`][clinify.clin_part_style] given to ``group_label``
    is removed. Column and row styles, rules and spacing are kept.

    Args:
        x: The table (or document).
        **kwargs: Accepted and ignored, as in R.

    Returns:
        A new table (or document).
    """
    return _apply_surface(x, "grouplabel")


# ---------------------------------------------------------------------------
# option registry

_KEYS = ("docx", "titles", "footnotes", "table", "caption", "grouplabel", "house_style", "preview_pages")


def _initial() -> dict:
    return {
        "docx": PageSetup(),
        "titles": clinify_titles_default,
        "footnotes": clinify_footnotes_default,
        "table": clinify_table_default,
        "caption": clinify_caption_default,
        "grouplabel": clinify_grouplabel_default,
        "house_style": None,
        "preview_pages": 3,
    }


def _validate(key: str, value: Any) -> Any:
    if key not in _KEYS:
        raise KeyError("unknown option %r; options are %s" % (key, _KEYS))
    if key == "docx":
        if not isinstance(value, PageSetup):
            raise TypeError("option 'docx' must be a PageSetup")
    elif key == "house_style":
        if value is not None and not isinstance(value, HouseStyle):
            raise TypeError("option 'house_style' must be a HouseStyle or None")
    elif key == "preview_pages":
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError("option 'preview_pages' must be an integer >= 0")
    else:
        if not callable(value):
            raise TypeError("option %r must be a function ClinTable -> ClinTable" % key)
    return value


class Options:
    """The option registry, the Python counterpart of R options. Use the instance ``clinify.options``.

    Keys:

    - ``docx``: the [`PageSetup`][clinify.PageSetup] used when a document is written.
    - ``titles``, ``footnotes``, ``table``, ``caption``, ``grouplabel``: functions taking and
      returning a ``ClinTable``, applied by [`clintable`][clinify.clintable] to set the look of one
      surface (default: the ``clinify_*_default`` functions).
    - ``house_style``: a [`HouseStyle`][clinify.HouseStyle] for new tables, or ``None`` for the
      library's own.
    - ``preview_pages``: number of pages an HTML preview shows (integer >= 0, default 3).

    Example:
        ```python
        clinify.options.set(docx=PageSetup.a4())
        with clinify.options.using(preview_pages=5):
            ...
        clinify.options.reset()
        ```
    """

    def __init__(self):
        self._var: contextvars.ContextVar[dict] = contextvars.ContextVar("clinify_options")
        self._global = _initial()

    def _current(self) -> dict:
        return self._var.get(self._global)

    def get(self, key: str) -> Any:
        """The current value of an option.

        Raises:
            KeyError: An unknown key.
        """
        if key not in _KEYS:
            raise KeyError("unknown option %r" % key)
        return self._current()[key]

    def set(self, **kw) -> None:
        """Set options from now on (inside a ``using`` block: until the block ends).

        Args:
            **kw: Key = value.

        Raises:
            KeyError: An unknown key.
            TypeError: A value of the wrong type for its key.
            ValueError: A bad ``preview_pages``.
        """
        cur = self._current()
        new = dict(cur)
        for k, v in kw.items():
            new[k] = _validate(k, v)
        if cur is self._global:
            self._global = new
        else:
            self._var.set(new)

    @contextlib.contextmanager
    def using(self, **kw) -> Iterator["Options"]:
        """Set options inside a ``with`` block only; the earlier values return when it ends.

        Each thread and asynchronous context sees its own values.

        Args:
            **kw: Key = value, checked as by [`set`][clinify.defaults.Options.set].
        """
        new = dict(self._current())
        for k, v in kw.items():
            new[k] = _validate(k, v)
        token = self._var.set(new)
        try:
            yield self
        finally:
            self._var.reset(token)

    def reset(self) -> None:
        """Restore the library's defaults."""
        self._global = _initial()

    def house_style(self) -> HouseStyle:
        """The house style for new tables: the registered one, or the library's."""
        return self.get("house_style") or LIBRARY_HOUSE_STYLE

    def surface_functions(self) -> list[Callable]:
        """The five registered surface functions, in the order ``clintable`` applies them."""
        cur = self._current()
        return [cur["titles"], cur["footnotes"], cur["table"], cur["caption"], cur["grouplabel"]]


options = Options()


def clinify_docx_default() -> PageSetup:
    """The page setup in force, ``clinify.options.get("docx")``.

    Returns:
        A [`PageSetup`][clinify.PageSetup].
    """
    return options.get("docx")


__all__ = [
    "PageSetup", "options", "clinify_docx_default", "clinify_titles_default", "clinify_footnotes_default",
    "clinify_table_default", "clinify_caption_default", "clinify_grouplabel_default", "LIBRARY_HOUSE_STYLE",
]
