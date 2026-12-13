"""clinify: write paginated clinical study tables and listings to Word .docx files.

A port of the R package clinify, implemented from the clean-room specification
(``atorus-research/clinify-cleanroom-spec``, tag ``spec-v2``).  Every ``clin_*`` function that
takes a table first is also a method of ``ClinTable`` (and, where it accepts one, of ``ClinDoc``).
Documentation: https://atorus-research.github.io/clinify-python/
"""

from __future__ import annotations

import functools

from .defaults import (
    PageSetup,
    clinify_caption_default,
    clinify_docx_default,
    clinify_footnotes_default,
    clinify_grouplabel_default,
    clinify_table_default,
    clinify_titles_default,
    options,
)
from .doc import ClinDoc, as_clindoc, clindoc, write_clindoc
from .errors import ClinColumnError, ClinifyError, ClinPaginationError
from .look import (
    UNSET,
    HouseStyle,
    Look,
    Rule,
    clin_column_style,
    clin_house_style,
    clin_part_style,
    clin_row_style,
    clin_rules,
)
from .paging import PlannedPage, make_grouped_pagenums
from .table import (
    ClinTable,
    clin_alt_pages,
    clin_auto_page,
    clin_col_widths,
    clin_column_headers,
    clin_default_table_width,
    clin_group_by,
    clin_group_pad,
    clin_header_pad,
    clin_page_by,
    clin_row_height,
    clin_spanner_rule,
    clin_table_align,
    clintable,
)
from .titles import (
    TextBlock,
    TextLine,
    clin_add_footnote_page,
    clin_add_footnotes,
    clin_add_titles,
    clin_replace_pagenums,
    new_title_footnote,
)

__version__ = "0.1.0"

_TABLE_METHODS = (
    clin_page_by, clin_group_by, clin_alt_pages, clin_auto_page, clin_column_headers, clin_col_widths,
    clin_spanner_rule, clin_row_height, clin_header_pad, clin_group_pad, clin_table_align,
    clin_add_titles, clin_add_footnotes, clin_add_footnote_page, clin_replace_pagenums,
    clin_part_style, clin_column_style, clin_row_style, clin_rules, clin_house_style,
)
_DOC_METHODS = (
    clin_add_titles, clin_add_footnotes, clin_add_footnote_page, clin_replace_pagenums,
    clin_part_style, clin_rules, clin_house_style,
)


def _method(fn):
    @functools.wraps(fn)
    def method(self, *args, **kwargs):
        return fn(self, *args, **kwargs)

    return method


for _fn in _TABLE_METHODS:
    setattr(ClinTable, _fn.__name__, _method(_fn))
for _fn in _DOC_METHODS:
    setattr(ClinDoc, _fn.__name__, _method(_fn))
ClinTable.write_clindoc = _method(write_clindoc)
ClinDoc.write_clindoc = _method(write_clindoc)
del _fn

__all__ = [
    "ClinTable", "ClinDoc", "clintable", "clindoc", "as_clindoc", "write_clindoc",
    "clin_page_by", "clin_group_by", "clin_alt_pages", "clin_auto_page", "clin_column_headers",
    "clin_col_widths", "clin_spanner_rule", "clin_row_height", "clin_header_pad", "clin_group_pad",
    "clin_table_align", "clin_default_table_width", "clin_add_titles", "clin_add_footnotes",
    "clin_add_footnote_page", "new_title_footnote", "make_grouped_pagenums", "clin_replace_pagenums",
    "clinify_titles_default", "clinify_footnotes_default", "clinify_table_default",
    "clinify_caption_default", "clinify_grouplabel_default", "clinify_docx_default", "options",
    "Look", "Rule", "HouseStyle", "UNSET", "PageSetup", "TextBlock", "TextLine", "PlannedPage",
    "clin_part_style", "clin_column_style", "clin_row_style", "clin_rules", "clin_house_style",
    "ClinifyError", "ClinColumnError", "ClinPaginationError",
]
