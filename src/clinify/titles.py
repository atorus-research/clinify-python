"""Titles, footnotes and the footnote page (spec 01 §4.13)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping, Optional, Sequence

from .frames import adapt, is_frame

LINE_ALIGNS = ("left", "center", "right", "split")
RESERVED_TOKENS = ("PAGE", "NUMPAGES")
_TOKEN = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


@dataclass(frozen=True)
class TextLine:
    """One title or footnote line: 1, 2 (split) or 3 parts.

    ``align`` is ``None`` when the line takes its default (centred title, left footnote,
    split for two parts); an explicit value wins over every look (02 §2.5).
    """

    parts: tuple[str, ...]
    align: Optional[str] = None

    @property
    def effective_align(self) -> Optional[str]:
        if len(self.parts) >= 2:
            return "split"
        return self.align


@dataclass(frozen=True)
class TextBlock:
    lines: tuple[TextLine, ...]
    tokens: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    sect: str = "titles"

    def render_line(self, line: TextLine) -> tuple[str, ...]:
        return tuple(apply_tokens(p, self.tokens) for p in line.parts)


def apply_tokens(text: str, tokens: Mapping[str, str]) -> str:
    if not tokens:
        return text

    def sub(m):
        name = m.group(1)
        return tokens[name] if name in tokens else m.group(0)

    return _TOKEN.sub(sub, text)


def _check_tokens(tokens) -> Mapping[str, str]:
    if tokens is None:
        return MappingProxyType({})
    if not isinstance(tokens, Mapping):
        raise TypeError("tokens must be a mapping of NAME to value")
    out = {}
    for k, v in tokens.items():
        if not isinstance(k, str):
            raise TypeError("token names must be strings")
        if k in RESERVED_TOKENS:
            raise ValueError("{%s} becomes a Word page-number field and cannot be given as a token" % k)
        out[k] = str(v)
    return MappingProxyType(out)


def _as_parts(item: Any, max_parts: int) -> tuple[str, ...]:
    if isinstance(item, str):
        return (item,)
    if isinstance(item, (list, tuple)):
        if not 1 <= len(item) <= max_parts:
            raise ValueError("each line may hold 1 to %d elements; got %d" % (max_parts, len(item)))
        for p in item:
            if not isinstance(p, str):
                raise TypeError("line elements must be strings; got %r" % (p,))
        return tuple(item)
    raise TypeError("each line must be a string or a sequence of strings; got %r" % (item,))


def _check_align(parts: tuple[str, ...], align: Optional[str]) -> Optional[str]:
    if align is None:
        return None
    if align not in LINE_ALIGNS:
        raise ValueError("align values must be one of %s or None; got %r" % (LINE_ALIGNS, align))
    if len(parts) == 2 and align != "split":
        raise ValueError("a two-element line can only be 'split'")
    if len(parts) == 1 and align == "split":
        raise ValueError("a one-element line cannot be 'split'")
    if len(parts) == 3 and align != "split":
        raise ValueError("a three-element line is laid out left/center/right; align must be None")
    return None if len(parts) >= 2 else align


def _aligns_for(n: int, align: Any) -> list[Optional[str]]:
    if align is None or isinstance(align, str):
        return [align] * n
    if isinstance(align, (list, tuple)):
        if len(align) == 1:
            return list(align) * n
        if len(align) != n:
            raise ValueError("align must have one value per line (%d) or a single value" % n)
        return [None if (a is None or (isinstance(a, float) and a != a)) else a for a in align]
    raise TypeError("align must be a string, None or a sequence of them")


def _build_lines(items: Sequence[Any], align: Any, max_parts: int) -> tuple[TextLine, ...]:
    parts = [_as_parts(i, max_parts) for i in items]
    aligns = _aligns_for(len(parts), align)
    return tuple(TextLine(p, _check_align(p, a)) for p, a in zip(parts, aligns))


_TYPES = {"title": "titles", "titles": "titles", "footnote": "footnotes", "footnotes": "footnotes",
          "footnote_page": "footnote_page", "footnote_pages": "footnote_page"}


def _lines_from_frame(df: Any, sect: str, align: Any) -> Optional[tuple[TextLine, ...]]:
    ad = adapt(df)
    if "type" not in ad.names or "text1" not in ad.names:
        raise ValueError("a title/footnote spec needs the columns 'type' and 'text1'")
    if align is not None and "align" in ad.names:
        raise ValueError("align cannot be given when the spec has an 'align' column")
    types = ad.text("type")
    t1 = ad.text("text1")
    t2 = ad.text("text2") if "text2" in ad.names else [""] * ad.n_rows
    al = ad.text("align") if "align" in ad.names else [""] * ad.n_rows
    rows = []
    for i in range(ad.n_rows):
        key = _TYPES.get(types[i].strip().lower())
        if key is None:
            raise ValueError("unknown type %r in title/footnote spec" % types[i])
        if key == sect:
            rows.append(i)
    if not rows:
        return None
    items = [(t1[i], t2[i]) if t2[i] != "" else t1[i] for i in rows]
    if "align" in ad.names:
        align = [al[i] if al[i] != "" else None for i in rows]
    return _build_lines(items, align, 2)


def new_title_footnote(x, sect: str = "titles", align: Any = None) -> TextBlock:
    """Build a prepared block of lines (1 to 3 elements each) for the ``ft`` argument."""
    if sect not in ("titles", "footnotes", "footnote_page"):
        raise ValueError("sect must be 'titles', 'footnotes' or 'footnote_page'")
    if not isinstance(x, (list, tuple)):
        raise TypeError("x must be a list of lines")
    return TextBlock(_build_lines(x, align, 3), sect=sect)


def _add(x, sect: str, ls, ft, align, tokens):
    from .doc import ClinDoc
    from .table import ClinTable

    if not isinstance(x, (ClinTable, ClinDoc)):
        raise TypeError("x must be a ClinTable or ClinDoc; got %s" % type(x).__name__)
    if ft is not None:
        if ls is not None:
            raise ValueError("ls and ft cannot be used together")
        if align is not None or tokens is not None:
            raise ValueError("align and tokens cannot be used with ft")
        if not isinstance(ft, TextBlock):
            raise TypeError("ft must be a TextBlock made by new_title_footnote()")
        return x._replace(**{sect: ft})
    if ls is None:
        raise ValueError("give ls or ft")
    tok = _check_tokens(tokens)
    if is_frame(ls):
        lines = _lines_from_frame(ls, sect, align)
        if lines is None:
            return x
    elif isinstance(ls, (list, tuple)):
        lines = _build_lines(ls, align, 2)
    elif isinstance(ls, str):
        lines = _build_lines([ls], align, 2)
    else:
        raise TypeError("ls must be a list of lines or a data frame spec")
    return x._replace(**{sect: TextBlock(lines, tok, sect)})


def clin_add_titles(x, ls=None, ft=None, align=None, tokens=None):
    """Set the title lines (page header) of a table or document."""
    return _add(x, "titles", ls, ft, align, tokens)


def clin_add_footnotes(x, ls=None, ft=None, align=None, tokens=None):
    """Set the footnote lines (page footer) of a table or document."""
    return _add(x, "footnotes", ls, ft, align, tokens)


def clin_add_footnote_page(x, ls=None, ft=None, align=None, tokens=None):
    """Set the lines of the footnote page, printed as the first page of the document."""
    return _add(x, "footnote_page", ls, ft, align, tokens)


def clin_replace_pagenums(x):
    """Kept for compatibility: page-number tokens always become fields (Q20), so this returns ``x``."""
    from .doc import ClinDoc
    from .table import ClinTable

    if not isinstance(x, (ClinTable, ClinDoc)):
        raise TypeError("x must be a ClinTable or ClinDoc; got %s" % type(x).__name__)
    return x


__all__ = [
    "TextLine", "TextBlock", "new_title_footnote", "clin_add_titles", "clin_add_footnotes",
    "clin_add_footnote_page", "clin_replace_pagenums",
]
