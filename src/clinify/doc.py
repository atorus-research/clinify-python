"""Documents: ``ClinDoc``, ``clindoc``, ``as_clindoc`` and ``write_clindoc`` (spec 01 §5)."""

from __future__ import annotations

import dataclasses
import os
import tempfile
import warnings
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, BinaryIO, Mapping, Optional, Sequence, Union

from .look import HouseStyle, PartStyle, Rule
from .table import ClinTable, PitchSpec
from .titles import TextBlock

_EMPTY: Mapping = MappingProxyType({})


def _no_entries() -> Mapping:
    """Default for mapping fields (a field default must be hashable from Python 3.11)."""
    return _EMPTY


@dataclass(frozen=True)
class DocSpec:
    tables: tuple[ClinTable, ...]
    titles: Optional[TextBlock] = None
    footnotes: Optional[TextBlock] = None
    footnote_page: Optional[TextBlock] = None
    part_styles: Mapping[str, PartStyle] = dataclasses.field(default_factory=_no_entries)
    surface_styles: Mapping[str, PartStyle] = dataclasses.field(default_factory=_no_entries)
    rules: Mapping[str, Optional[Rule]] = dataclasses.field(default_factory=_no_entries)
    house: Optional[HouseStyle] = None
    # Pitches of the document's own titles, footnotes and footnote page.  One table wrapped by
    # as_clindoc keeps that table's; a document of several tables uses the library defaults,
    # whatever its tables set (Q-5, answered by the R clinify maintainer).
    pitch: PitchSpec = PitchSpec()


class ClinDoc:
    """An immutable document of one or more tables, with one set of titles and footnotes."""

    __slots__ = ("_spec",)

    def __init__(self, spec: DocSpec):
        object.__setattr__(self, "_spec", spec)

    def __setattr__(self, name, value):
        raise AttributeError("ClinDoc is immutable")

    def _replace(self, **changes) -> "ClinDoc":
        return ClinDoc(dataclasses.replace(self._spec, **changes))

    @property
    def spec(self) -> DocSpec:
        return self._spec

    @property
    def tables(self) -> tuple[ClinTable, ...]:
        return self._spec.tables

    def pages(self):
        """Planned pages of every table, in document order (the footnote page is not included)."""
        from .paging import plan_pages

        out = []
        for i, t in enumerate(self._spec.tables):
            out.extend(plan_pages(t._spec, i))
        return tuple(out)

    def __repr__(self) -> str:
        return "<ClinDoc: %d table(s), %d planned pages%s>" % (
            len(self._spec.tables), len(self.pages()), ", footnote page" if self._spec.footnote_page else "",
        )

    def to_html(self, pages: Optional[Sequence[int]] = None) -> str:
        from .preview import preview_html

        return preview_html(self, pages)

    def _repr_html_(self) -> str:
        return self.to_html()


def as_clindoc(x: ClinTable) -> ClinDoc:
    """Wrap one table; its titles, footnotes and footnote page become the document's."""
    if isinstance(x, ClinDoc):
        return x
    if not isinstance(x, ClinTable):
        raise TypeError("x must be a ClinTable; got %s" % type(x).__name__)
    s = x._spec
    text_parts = ("titles", "footnotes", "footnote_page")
    return ClinDoc(
        DocSpec(
            tables=(x,),
            titles=s.titles,
            footnotes=s.footnotes,
            footnote_page=s.footnote_page,
            part_styles=MappingProxyType({k: v for k, v in s.part_styles.items() if k in text_parts}),
            surface_styles=MappingProxyType({k: v for k, v in s.surface_styles.items() if k in text_parts}),
            rules=MappingProxyType(dict(s.rules)),
            house=s.house,
            pitch=s.pitch,
        )
    )


def clindoc(*tables: Union[ClinTable, Sequence[ClinTable]]) -> ClinDoc:
    """Create a document from tables given separately or as one list."""
    from .defaults import options

    flat: list[ClinTable] = []
    for t in tables:
        if isinstance(t, ClinTable):
            flat.append(t)
        elif isinstance(t, (list, tuple)):
            for u in t:
                if not isinstance(u, ClinTable):
                    raise TypeError("clindoc() takes ClinTable objects; got %s" % type(u).__name__)
                flat.append(u)
        else:
            raise TypeError("clindoc() takes ClinTable objects; got %s" % type(t).__name__)
    if not flat:
        raise ValueError("clindoc() needs at least one table")
    if len(flat) == 1:
        return as_clindoc(flat[0])
    if any(t._spec.titles or t._spec.footnotes or t._spec.footnote_page for t in flat):
        warnings.warn(
            "titles and footnotes of the individual tables are ignored in a document of several tables; "
            "set them on the ClinDoc with clin_add_titles / clin_add_footnotes / clin_add_footnote_page",
            UserWarning,
            stacklevel=2,
        )
    return ClinDoc(DocSpec(tables=tuple(flat), house=options.house_style()))


def write_clindoc(x: Union[ClinTable, ClinDoc], file: Union[str, os.PathLike, BinaryIO], *, compresslevel: int = 6) -> None:
    """Write a table or document to a .docx file (a path, written atomically, or a binary file object)."""
    from .defaults import clinify_docx_default
    from .docx.writer import write_document

    if isinstance(x, ClinTable):
        x = as_clindoc(x)
    if not isinstance(x, ClinDoc):
        raise TypeError("x must be a ClinTable or ClinDoc; got %s" % type(x).__name__)
    if isinstance(compresslevel, bool) or not isinstance(compresslevel, int) or not 0 <= compresslevel <= 9:
        raise ValueError("compresslevel must be an integer from 0 to 9")
    setup = clinify_docx_default()
    if isinstance(file, (str, os.PathLike)):
        path = os.fspath(file)
        folder = os.path.dirname(os.path.abspath(path))
        fd, tmp = tempfile.mkstemp(prefix=".clinify-", suffix=".docx.tmp", dir=folder)
        try:
            with os.fdopen(fd, "wb") as fh:
                write_document(x, fh, setup, compresslevel)
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return None
    if not hasattr(file, "write"):
        raise TypeError("file must be a path or a binary file object")
    write_document(x, file, setup, compresslevel)
    return None


__all__ = ["ClinDoc", "clindoc", "as_clindoc", "write_clindoc"]
