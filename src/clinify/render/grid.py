"""Per-page grids: cells, spans, looks, rules and spacing (spec 03 §3.5-3.6, 05)."""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field, replace
from typing import Any, Iterable, Iterator, Mapping, Optional, Sequence

from .. import _vec as V
from .. import defaults as D
from ..look import EMPTY_LOOK, HouseStyle, Look, PartStyle, Rule
from ..paging import PlannedPage, column_sets, displayed_columns, notempty, plan_pages, starts

TABLE_PARTS = ("header", "body", "group_label", "caption")


# ---------------------------------------------------------------------------
# header depth and merging (03 §3.5.1)


def header_depth(spec) -> int:
    cols = displayed_columns(spec)
    cells = spec.header.cells
    return max((len(cells[c]) for c in cols), default=1)


def validate_merge(merge: Any, depth: int) -> None:
    resolve_merge(merge, depth, strict=True)


def resolve_merge(merge: Any, depth: int, strict: bool = False) -> tuple[bool, ...]:
    """Which header rows merge identical adjacent cells (01 §4.5)."""
    if merge is True or merge == "all":
        return (True,) * depth
    if merge is False or merge == "none":
        return (False,) * depth
    if merge == "spanners":
        return (True,) * (depth - 1) + (False,)
    if isinstance(merge, str):
        raise ValueError("merge must be True, False, 'all', 'none', 'spanners' or a sequence; got %r" % merge)
    if V.is_integer(merge):
        merge = [int(merge)]
    if not (isinstance(merge, (list, tuple)) or V.is_array(merge)) or len(merge) == 0:
        raise ValueError("merge must be True, False, 'all', 'none', 'spanners' or a non-empty sequence")
    items = list(merge)
    if all(V.is_bool(m) for m in items):
        if len(items) != depth:
            if strict:
                raise ValueError("a logical merge must have one value per header row (%d)" % depth)
            items = (items + [False] * depth)[:depth]
        return tuple(bool(m) for m in items)
    if not all(V.is_integer(m) for m in items):
        raise ValueError("merge rows must be all integers or all booleans")
    items = [int(m) for m in items]
    if any(m == 0 for m in items) or (any(m > 0 for m in items) and any(m < 0 for m in items)):
        raise ValueError("merge rows cannot mix positive and negative numbers or contain 0")
    if strict and any(abs(m) > depth for m in items):
        raise ValueError("merge row out of range: the header has %d rows" % depth)
    if items[0] > 0:
        return tuple((r + 1) in items for r in range(depth))
    excl = {-m for m in items}
    return tuple((r + 1) not in excl for r in range(depth))


def header_runs(texts: list[list[str]], merge: Sequence[bool]) -> list[list[tuple[int, int]]]:
    """Runs ``(start, span)`` per header row for one page's columns."""
    depth = len(texts)
    ncol = len(texts[0]) if texts else 0
    bottom = texts[-1] if texts else []
    joined_prev: Optional[list[bool]] = None
    out = []
    for r in range(depth):
        joins = [False] * max(ncol - 1, 0)
        if merge[r]:
            for c in range(ncol - 1):
                j = texts[r][c] == texts[r][c + 1]
                if j and r > 0 and merge[r - 1] and joined_prev is not None:
                    j = joined_prev[c]
                if j and r < depth - 1 and texts[r][c] == "":
                    # Q16: a blank run is cut where the bottom-row text changes from blank to non-blank
                    if bottom[c] == "" and bottom[c + 1] != "":
                        j = False
                joins[c] = j
        runs = []
        start = 0
        for c in range(1, ncol + 1):
            if c == ncol or not joins[c - 1]:
                runs.append((start, c - start))
                start = c
        out.append(runs)
        joined_prev = joins
    return out


# ---------------------------------------------------------------------------
# grid values


@dataclass
class Cell:
    text: str
    span: int
    look: Look
    rule_below: Optional[Rule] = None
    rule_above: Optional[Rule] = None
    fields: bool = False
    margin_top: float = 0.0  # points
    margin_bottom: float = 0.0
    width: int = 0  # twips, sum of the grid columns covered
    keep_next: bool = False
    leading: Optional[float] = None  # header_leading
    space_after: int = 0  # twips of paragraph space after (BODY_ROW_EXTRA)
    forced_align: Optional[str] = None  # title split/three-part cells


@dataclass
class GridRow:
    kind: str  # group_label | header | body | caption | titles | footnotes | footnote_page
    cells: list
    pitch: Optional[float] = None
    pitch_rule: str = "atleast"
    repeat: bool = False
    cant_split: bool = False
    data_row: Optional[int] = None


@dataclass
class PageGrid:
    widths_twips: tuple
    align: str
    label_row: Optional[GridRow]
    header_rows: list
    body_rows: Iterator
    caption_row: Optional[GridRow]
    layout_key: int = 0
    table_index: int = 0

    def raw_rows(self) -> Iterator[GridRow]:
        """The rows top to bottom, each rule only on the cells it was assigned to."""
        if self.label_row is not None:
            yield self.label_row
        yield from self.header_rows
        yield from self.body_rows
        if self.caption_row is not None:
            yield self.caption_row

    @property
    def rows(self) -> Iterator[GridRow]:
        """The rows top to bottom, with every rule between two rows on both sides (03 §3.5.1)."""
        return chain_rows(self.raw_rows())


# ---------------------------------------------------------------------------
# rules between two rows (03 §3.5.1 step 5, 06 §6.6; Q22)
#
# A rule on a boundary between two rows of one table is given to the cells above it as
# ``rule_below`` and, identically, to the cells directly below it over the same columns as
# ``rule_above``, so the writer puts it on both sides of the boundary (06 §6.6).  Word, given only
# the w:bottom border of a row other than the first, drew the line 0.75-2 pt higher than the
# reference; given both sides, at the reference (word-check/, runs 2 and 3).  A cell below gets the
# copy only when every cell above it carries the same rule; otherwise the rule stays on the upper
# side only over those columns.  A cell with a top rule of its own (``above_caption``, which wins
# over ``end_of_body`` at that boundary, see ``_body_rows``) keeps it.  Rules on an outer edge of a
# table (the top of its first row, the bottom of its last) have no row on the other side and stay
# on their one edge.


def ruled_spans(row: GridRow) -> Optional[list]:
    """(first grid column, end column, rule below) of each cell of ``row``; None if no rule below."""
    cells = row.cells
    for c in cells:
        if c.rule_below is not None:
            break
    else:
        return None
    out = []
    col = 0
    for c in cells:
        out.append((col, col + c.span, c.rule_below))
        col += c.span
    return out


def carry_rules(spans: Optional[list], row: GridRow) -> GridRow:
    """``row`` with each rule of the row above (``spans``) copied onto the top of the cells under it."""
    if spans is None:
        return row
    cells = []
    col = 0
    changed = False
    for c in row.cells:
        a, z = col, col + c.span
        col = z
        if c.rule_above is None:
            over = [r for s, e, r in spans if s < z and e > a]
            if over and over[0] is not None and all(r == over[0] for r in over):
                c = replace(c, rule_above=over[0])
                changed = True
        cells.append(c)
    return replace(row, cells=cells) if changed else row


def chain_rows(rows: Iterable[GridRow], spans: Optional[list] = None) -> Iterator[GridRow]:
    """The rows of one table in order, each carrying the rules of the row above (see above)."""
    for row in rows:
        row = carry_rules(spans, row)
        spans = ruled_spans(row)
        yield row


# ---------------------------------------------------------------------------
# looks and rules


def effective_house(house: Optional[HouseStyle]) -> HouseStyle:
    """The library's house style with a registered one laid over it."""
    # A registered HouseStyle is laid over the library's, not a replacement for it
    # (confirmed by the R clinify maintainer, answer to Q-3).
    lib = D.LIBRARY_HOUSE_STYLE
    if house is None or house is lib:
        return lib
    parts = dict(lib.parts)
    for p, ps in house.parts.items():
        base = parts.get(p, PartStyle())
        parts[p] = PartStyle(ps.whole.merged_over(base.whole), {**base.keyed, **{k: v.merged_over(base.keyed.get(k, EMPTY_LOOK)) for k, v in ps.keyed.items()}})
    rules = dict(lib.rules)
    rules.update(house.rules)
    return HouseStyle(parts=parts, columns=dict(house.columns), rules=rules)


def effective_rules(spec_rules: Mapping, house: HouseStyle) -> dict:
    out = dict(D.LIBRARY_HOUSE_STYLE.rules)
    out.update(house.rules)
    out.update(spec_rules)
    return out


def _part_levels(ps: Optional[PartStyle], key: Optional[int]) -> list[Look]:
    if ps is None:
        return []
    out = [ps.whole]
    if key is not None and key in ps.keyed:
        out.append(ps.keyed[key])
    return out


class LookResolver:
    """Resolves the effective look of a cell (02 §2.5), caching by (part, key, column)."""

    def __init__(self, house: HouseStyle, surface: Mapping, parts: Mapping, column_styles: Mapping):
        self.house = house
        self.surface = surface
        self.parts = parts
        self.column_styles = column_styles
        self._cache: dict = {}
        self._overlay: dict = {}

    def look(self, part: str, key: Optional[int] = None, column: Optional[str] = None, extra: Optional[Look] = None) -> Look:
        ck = (part, key, column, extra)
        lk = self._cache.get(ck)
        if lk is not None:
            return lk
        in_table = part in TABLE_PARTS
        levels: list[Look] = []
        # 2. house style
        if in_table:
            levels += _part_levels(self.house.parts.get("table"), None)
        levels += _part_levels(self.house.parts.get(part), key)
        if part == "body" and column is not None and column in self.house.columns:
            levels.append(self.house.columns[column])
        # 3. surface defaults
        if extra is not None:
            levels.append(extra)
        if in_table:
            levels += _part_levels(self.surface.get("table"), None)
        levels += _part_levels(self.surface.get(part), key)
        # 4. part styles
        if in_table:
            levels += _part_levels(self.parts.get("table"), None)
        levels += _part_levels(self.parts.get(part), key)
        # 5. column styles
        if column is not None and part in ("body", "header"):
            cs = self.column_styles.get((column, part))
            if cs is not None:
                levels.append(cs)
        lk = D.BASE_LOOK
        for lv in levels:
            lk = lv.merged_over(lk)
        self._cache[ck] = lk
        return lk

    def overlay(self, base: Look, styles: tuple) -> Look:
        """Row styles (level 6) over a cached look; results are cached so objects are shared."""
        k = (id(base), tuple(id(s) for s in styles))
        lk = self._overlay.get(k)
        if lk is None:
            lk = base
            for s in styles:
                lk = s.merged_over(lk)
            self._overlay[k] = (lk, base, styles)
            return lk
        return lk[0]


# ---------------------------------------------------------------------------
# widths (05 §5.7.1)


def _round(x: float) -> int:
    return int(math.floor(x + 0.5))


def column_widths(columns: Sequence[str], widths: Mapping[str, float], total: int) -> tuple[int, ...]:
    named = {c: widths[c] for c in columns if c in widths}
    unnamed = [c for c in columns if c not in widths]
    s = sum(named.values())
    if s > 1 + 1e-9:
        warnings.warn(
            "column widths on a page sum to %.3f, more than 1; they are scaled down to fit" % s,
            UserWarning,
            stacklevel=4,
        )
        named = {c: f / s for c, f in named.items()}
    tw = {c: _round(f * total) for c, f in named.items()}
    if unnamed:
        left = total - sum(tw.values())
        share = left // len(unnamed)
        if share <= 0:
            # Nothing is left for the columns without a width: an error naming them
            # (confirmed by the R clinify maintainer, answer to Q-2).
            from ..errors import ClinifyError

            raise ClinifyError(
                "column widths leave no room for the columns without a width (%s)" % ", ".join(unnamed)
            )
        for c in unnamed:
            tw[c] = share
        tw[unnamed[-1]] += left - share * len(unnamed)
    return tuple(tw[c] for c in columns)


# ---------------------------------------------------------------------------
# table renderer


class TableRenderer:
    """Everything needed to build the grids of one table's pages, computed once."""

    def __init__(self, spec, setup, table_index: int = 0):
        self.spec = spec
        self.setup = setup
        self.table_index = table_index
        self.plan = plan_pages(spec, table_index)
        self.depth = header_depth(spec)
        self.merge = resolve_merge(spec.header.merge, self.depth)
        self.house = effective_house(spec.house)
        self.rules = effective_rules(spec.rules, self.house)
        self.looks = LookResolver(self.house, spec.surface_styles, spec.part_styles, spec.column_styles)
        self.sets = column_sets(spec)
        self.data = spec.data
        n = self.data.n_rows
        p = spec.pitch
        self.body_pitch = p.body
        self.header_pitch = p.header
        self.pitch_rule = p.effective_rule
        # group padding (05 §5.5.4)
        self.pad = None
        if spec.group_pad is not None:
            self.pad = starts(self.data, spec.group_pad.pad_by, spec.group_pad.when)
        # Word-driven flow (04 §4.7)
        self.auto_starts = None
        if spec.auto_page is not None:
            self.auto_starts = starts(self.data, spec.auto_page.group_var, spec.auto_page.when)
        # row styles (03 §3.6)
        self.row_style_idx = []
        for rs in spec.row_styles:
            self.row_style_idx.append((rs, self._row_style_index(rs, n)))
        self._layout_cache: dict = {}
        self._warn_keys()

    # -- helpers ---------------------------------------------------------

    def _warn_keys(self) -> None:
        for src in (self.spec.part_styles, self.spec.surface_styles):
            ps = src.get("header")
            if ps is not None:
                bad = [k for k in ps.keyed if k > self.depth]
                if bad:
                    warnings.warn("header levels %s are deeper than the header (%d rows) and have no effect" % (bad, self.depth), UserWarning, stacklevel=3)

    def _row_style_index(self, rs, n: int):
        """Per data row: the Look of this row style, or None."""
        if isinstance(rs.style, Look):
            ne = notempty(self.data, rs.by)
            return [rs.style if f else None for f in V.to_list(ne)]
        raw = self.data.raw(rs.by)
        miss = self.data.missing(rs.by)
        mapping = rs.style
        out = []
        for v, m in zip(V.to_list(raw), V.to_list(miss)):
            if m:
                out.append(None)
                continue
            try:
                out.append(mapping.get(v))
            except TypeError:
                out.append(None)
        return out

    def layout(self, k: int):
        """Widths, header texts, runs and cached looks for column set ``k``."""
        lay = self._layout_cache.get(k)
        if lay is None:
            lay = self._build_layout(k)
            self._layout_cache[k] = lay
        return lay

    def _build_layout(self, k: int):
        cols = self.sets[k]
        if not cols:
            from ..errors import ClinifyError

            raise ClinifyError("a page has no columns to display")
        widths = column_widths(cols, self.spec.widths, self.setup.content_width)
        depth = self.depth
        cells = self.spec.header.cells
        texts = []
        for r in range(depth):
            row = []
            for c in cols:
                lv = cells[c]
                pad = depth - len(lv)
                row.append("" if r < pad else lv[r - pad])
            texts.append(row)
        runs = header_runs(texts, self.merge)
        body_looks = [self.looks.look("body", None, c) for c in cols]
        return {
            "cols": cols,
            "widths": widths,
            "texts": texts,
            "runs": runs,
            "body_looks": body_looks,
            "header": {},
        }

    def header_rows(self, k: int, with_label: bool) -> list:
        lay = self.layout(k)
        cached = lay["header"].get(with_label)
        if cached is not None:
            return cached
        rows = self._build_header_rows(lay, with_label)
        lay["header"][with_label] = rows
        return rows

    def _header_margins(self, r: int, look: Look) -> tuple[float, float]:
        depth = self.depth
        above = D.HEADER_OUTER if r == 1 else D.HEADER_INNER
        below = D.HEADER_OUTER if r == depth else D.HEADER_INNER
        if look.space_above is not None:
            above = look.space_above
        if look.space_below is not None:
            below = look.space_below
        for rows, a, b in self.spec.header_pad.ops:
            if rows is None or r in rows:
                if a is not None:
                    above = a
                if b is not None:
                    below = b
        return above, below

    def _spanner_rule_value(self) -> Optional[Rule]:
        b = self.spec.spanner_rule.border
        if b is False:
            return None
        if isinstance(b, Rule):
            return b
        return self.rules.get("under_spanners") or Rule(1)

    def _build_header_rows(self, lay, with_label: bool) -> list:
        cols, widths, texts, runs = lay["cols"], lay["widths"], lay["texts"], lay["runs"]
        depth = self.depth
        sr = self.spec.spanner_rule
        governed = set()
        if sr is not None:
            governed = set(sr.rows) if sr.rows is not None else set(range(1, depth))
        default_rule = self.rules.get("under_spanners")
        leading = self.spec.pitch.header_leading
        out = []
        for r in range(1, depth + 1):
            row_cells = []
            for start, span in runs[r - 1]:
                text = texts[r - 1][start]
                col = cols[start] if (r == depth and span == 1) else None
                look = self.looks.look("header", r, col)
                above, below = self._header_margins(r, look)
                rule_below = None
                if r < depth:
                    if r in governed:
                        if span >= 2 and text != "":
                            rule_below = self._spanner_rule_value()
                    elif text != "":
                        rule_below = default_rule
                else:
                    rule_below = self.rules.get("under_header")
                rule_above = self.rules.get("above_header") if (r == 1 and not with_label) else None
                row_cells.append(
                    Cell(text, span, look, rule_below, rule_above, False, above, below,
                         sum(widths[start:start + span]), False, leading, 0)
                )
            out.append(GridRow("header", row_cells, self.header_pitch, self.pitch_rule, True, True))
        return out

    # -- pages -----------------------------------------------------------

    def page_grid(self, page: PlannedPage) -> PageGrid:
        k = page.alt_index
        lay = self.layout(k)
        widths = lay["widths"]
        total = sum(widths)
        label_row = None
        if page.label is not None:
            look = self.looks.look("group_label")
            above = look.space_above if look.space_above is not None else D.LABEL_ABOVE
            below = look.space_below if look.space_below is not None else (D.HEADER_INNER if self.depth > 1 else D.HEADER_OUTER)
            text = "\n".join(page.label)
            label_row = GridRow(
                "group_label",
                [Cell(text, len(widths), look, self.rules.get("under_group_label"), None, False, above, below, total)],
                self.body_pitch, self.pitch_rule, True, True,
            )
        caption_row = None
        if page.caption is not None:
            look = self.looks.look("caption")
            above = look.space_above if look.space_above is not None else D.CAPTION_PAD
            below = look.space_below if look.space_below is not None else D.CAPTION_PAD
            caption_row = GridRow(
                "caption",
                [Cell(page.caption, len(widths), look, None, self.rules.get("above_caption"), False, above, below, total)],
                self.body_pitch, self.pitch_rule,
            )
        return PageGrid(
            widths_twips=widths,
            align=self.spec.align,
            label_row=label_row,
            header_rows=self.header_rows(k, label_row is not None),
            body_rows=self._body_rows(page, lay),
            caption_row=caption_row,
            layout_key=k,
            table_index=self.table_index,
        )

    def _body_rows(self, page: PlannedPage, lay) -> Iterator[GridRow]:
        cols = lay["cols"]
        widths = lay["widths"]
        looks = lay["body_looks"]
        texts = [self.data.text(c) for c in cols]
        rows = V.to_list(page.rows)
        nrows = len(rows)
        rtb = self.spec.header_pad.rule_to_body
        pad = self.pad
        size = self.spec.group_pad.size if self.spec.group_pad is not None else 0.0
        auto = self.auto_starts
        end_rule = self.rules.get("end_of_body")
        # 06 §6.6, one rule per boundary: on a page with a caption, `above_caption` (when set) is the
        # rule between the last body row and the caption, written on both sides; `end_of_body` is
        # then not written there.  Without a caption, `end_of_body` is on the table's outer edge.
        if page.caption is not None:
            cap_rule = self.rules.get("above_caption")
            if cap_rule is not None:
                end_rule = cap_rule
        styles = self.row_style_idx
        n_data = self.data.n_rows
        pitch, prule = self.body_pitch, self.pitch_rule
        extra = D.BODY_ROW_EXTRA
        ncols = len(cols)
        col_index = {c: j for j, c in enumerate(cols)}
        for pos, i in enumerate(rows):
            if styles:
                hits = [(rs, idx[i]) for rs, idx in styles if idx[i] is not None]
            else:
                hits = ()
            if auto is not None:
                nxt = i + 1
                keep = pos < nrows - 1 and nxt < n_data and not auto[nxt]
                cant = True
            else:
                keep = False
                cant = False
            last = pos == nrows - 1
            cells = []
            for j in range(ncols):
                look = looks[j]
                if hits:
                    applied = tuple(lk for rs, lk in hits if rs.columns is None or cols[j] in rs.columns)
                    if applied:
                        look = self.looks.overlay(look, applied)
                s = look.space_above
                if pos == 0:
                    top = rtb if rtb is not None else (s or 0.0)
                elif pad is not None and pad[i]:
                    # Exactly `size` above the row's normal top spacing, as Word itself does
                    # (05 §5.5.4, Q23); the reference's extra ~5 pt is not reproduced.
                    top = (s or 0.0) + size
                else:
                    top = s or 0.0
                bottom = look.space_below or 0.0
                cells.append(
                    Cell(texts[j][i], 1, look, end_rule if last else None, None, False, top, bottom,
                         widths[j], keep, None, extra)
                )
            yield GridRow("body", cells, pitch, prule, False, cant, i)

    def grids(self) -> Iterator[PageGrid]:
        for page in self.plan:
            yield self.page_grid(page)


# ---------------------------------------------------------------------------
# title / footnote / footnote-page blocks (05 §5.8)


def split_equal(total: int, n: int) -> list[int]:
    share = total // n
    out = [share] * n
    out[-1] += total - share * n
    return out


def text_block_rows(block, part: str, looks: LookResolver, rules: Mapping, pitch: Optional[float], pitch_rule: str, total: int):
    """Rows and grid widths of a title, footnote or footnote-page table."""
    if block is None or not block.lines:
        return None
    nparts = {len(l.parts) for l in block.lines}
    if 3 in nparts and 2 in nparts:
        # Split and three-part lines together: a 6-column grid holds both layouts (accepted by
        # the R clinify maintainer, answer to Q-7, as it renders like the separate grids).
        ngrid = 6
    elif 3 in nparts:
        ngrid = 3
    else:
        ngrid = 2
    widths = split_equal(total, ngrid)
    rows = []
    nlines = len(block.lines)
    for ln, line in enumerate(block.lines, start=1):
        parts = block.render_line(line)
        extra = Look(align="center") if (part == "titles" and len(parts) == 1) else None
        look = looks.look(part, ln, None, extra)
        top = look.space_above or 0.0
        bottom = look.space_below or 0.0
        rule_above = None
        rule_below = None
        if ln == 1 and part == "footnotes":
            rule_above = rules.get("above_footnotes")
        if ln == 1 and part == "footnote_page":
            rule_above = rules.get("above_footnote_page")
        if ln == nlines and part == "titles":
            rule_below = rules.get("under_titles")
        cells = []
        if len(parts) == 1:
            forced = line.align  # explicit align wins over every look
            cells.append(Cell(parts[0], ngrid, look, rule_below, rule_above, True, top, bottom, total, forced_align=forced))
        else:
            span = ngrid // len(parts)
            aligns = ("left", "right") if len(parts) == 2 else ("left", "center", "right")
            for j, (t, a) in enumerate(zip(parts, aligns)):
                w = sum(widths[j * span:(j + 1) * span])
                cells.append(Cell(t, span, look, rule_below, rule_above, True, top, bottom, w, forced_align=a))
        rows.append(GridRow(part, cells, pitch, pitch_rule))
    return widths, rows
