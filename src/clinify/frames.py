"""Data frame adapters (spec 03 §3.2) and value-to-text conversion (spec 01 §2.1).

pandas, polars and numpy are optional: no frame library is imported unless an object of
that library is passed in, chosen from ``type(x).__module__``.  numpy, when installed, is
also used to vectorise comparisons (see ``_vec``); without it a polars frame's columns are
held as Python lists (answer to Q-4).
"""

from __future__ import annotations

import datetime as _dt
import math
from typing import Any, Sequence

from . import _vec as V

# ---------------------------------------------------------------------------
# value to text


def _is_missing_scalar(v: Any) -> bool:
    if v is None:
        return True
    if isinstance(v, float):
        return v != v
    mod = type(v).__module__
    if mod.startswith("pandas"):
        name = type(v).__name__
        if name in ("NAType", "NaTType"):
            return True
    if mod.startswith("numpy"):
        kind = getattr(getattr(v, "dtype", None), "kind", "")
        if kind == "f":
            return bool(v != v)
        if kind in "mM":
            import numpy as np

            return bool(np.isnat(v))
    return False


def _float_text(v: float) -> str:
    if math.isinf(v):
        return "Inf" if v > 0 else "-Inf"
    return format(v, ".15g")


def _datetime_text(v: _dt.datetime) -> str:
    s = v.strftime("%Y-%m-%d %H:%M:%S")
    if v.microsecond:
        s += ".%06d" % v.microsecond
    return s


def value_text(v: Any) -> str:
    """Display text of one value, following the table in spec 01 §2.1."""
    if isinstance(v, str):
        return v
    if _is_missing_scalar(v):
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return _float_text(v)
    if isinstance(v, _dt.datetime):
        return _datetime_text(v)
    if isinstance(v, _dt.date):
        return v.isoformat()
    mod = type(v).__module__
    if mod.startswith("numpy"):
        kind = v.dtype.kind
        if kind == "b":
            return "TRUE" if bool(v) else "FALSE"
        if kind in "iu":
            return str(int(v))
        if kind == "f":
            return _float_text(float(v))
        if kind == "M":
            import numpy as np

            unit = np.datetime_data(v.dtype)[0]
            if unit in ("Y", "M", "W", "D"):
                return str(v.astype("datetime64[D]"))
            return value_text(v.astype("datetime64[us]").item())
        if kind == "U" or kind == "S":
            return str(v)
    if mod.startswith("pandas") and type(v).__name__ == "Timestamp":
        return _datetime_text(v.to_pydatetime())
    return str(v)


def texts_of(values: Sequence[Any], missing: Sequence[bool]) -> list[str]:
    """Convert a column; each distinct value is converted once."""
    cache: dict = {}
    out: list[str] = []
    append = out.append
    for v, m in zip(values, missing):
        if m:
            append("")
            continue
        if isinstance(v, str):
            append(v)
            continue
        try:
            t = cache.get((type(v), v))
            if t is None:
                t = value_text(v)
                cache[(type(v), v)] = t
        except TypeError:  # unhashable
            t = value_text(v)
        append(t)
    return out


# ---------------------------------------------------------------------------
# adapters


class FrameAdapter:
    """Common behaviour of the adapters.  Subclasses fill ``_values``/``_missing``."""

    n_rows: int
    names: tuple[str, ...]

    def __init__(self, x: Any):
        self._frame = x
        self._raw_cache: dict[str, Any] = {}
        self._missing_cache: dict[str, Any] = {}
        self._text_cache: dict[str, list[str]] = {}
        self._coerce = False

    # -- to be provided by subclasses
    def _load(self, name: str) -> tuple[Any, Any]:  # pragma: no cover - abstract
        raise NotImplementedError

    # -- public protocol
    def _ensure(self, name: str) -> None:
        if name not in self._raw_cache:
            if name not in self.names:
                raise KeyError(name)
            raw, miss = self._load(name)
            self._raw_cache[name] = raw
            self._missing_cache[name] = miss

    def raw(self, name: str):
        """Values used for comparisons (a numpy array when numpy is available, else a list)."""
        if self._coerce:
            return V.object_column(self.text(name))
        self._ensure(name)
        return self._raw_cache[name]

    def missing(self, name: str):
        self._ensure(name)
        return self._missing_cache[name]

    def text(self, name: str) -> list[str]:
        t = self._text_cache.get(name)
        if t is None:
            self._ensure(name)
            t = texts_of(self._raw_cache[name], self._missing_cache[name])
            self._text_cache[name] = t
        return t

    def frame(self) -> Any:
        return self._frame

    def coerced(self) -> "FrameAdapter":
        """A view of the same frame whose comparisons use display text (coerce_character)."""
        other = type(self).__new__(type(self))
        other.__dict__.update(self.__dict__)
        other._coerce = True
        for n in self.names:  # eager conversion, as clintable(coerce_character=True) asks
            self.text(n)
        return other

    def labels(self) -> dict[str, str]:
        return {}


def _check_names(names) -> tuple[str, ...]:
    out = []
    for n in names:
        if not isinstance(n, str):
            raise TypeError("column names must be strings; got %r" % (n,))
        out.append(n)
    if len(set(out)) != len(out):
        raise ValueError("column names must be unique")
    return tuple(out)


class PandasAdapter(FrameAdapter):
    def __init__(self, x: Any):
        super().__init__(x)
        self.names = _check_names(list(x.columns))
        self.n_rows = len(x)

    def _load(self, name: str):
        import numpy as np
        import pandas as pd

        s = self._frame[name]
        miss = np.asarray(pd.isna(s), dtype=bool)
        if isinstance(s.dtype, pd.CategoricalDtype):
            vals = np.asarray(s.astype(object).to_numpy(), dtype=object)
        elif s.dtype.kind in "biuf":
            vals = s.to_numpy()
        else:
            vals = np.asarray(s.to_numpy(dtype=object), dtype=object)
        return vals, miss

    def labels(self) -> dict[str, str]:
        lab = getattr(self._frame, "attrs", {}).get("labels")
        return dict(lab) if lab else {}


class PolarsAdapter(FrameAdapter):
    def __init__(self, x: Any):
        if type(x).__name__ == "LazyFrame":
            x = x.collect()
        super().__init__(x)
        self.names = _check_names(list(x.columns))
        self.n_rows = x.height

    def _load(self, name: str):
        s = self._frame.get_column(name)
        miss = s.is_null()
        if s.dtype.is_float():
            miss = miss | s.is_nan().fill_null(False)
        has_missing = bool(miss.any())
        miss = V.flag_column(miss.to_list())
        if s.dtype.is_numeric() and not has_missing and V.numpy_enabled():
            vals = s.to_numpy()
        else:
            vals = V.object_column(s.to_list())
        return vals, miss


class NumpyAdapter(FrameAdapter):
    def __init__(self, x: Any):
        if x.dtype.names is None:
            raise TypeError("a numpy array must be a structured array with named fields")
        super().__init__(x)
        self.names = _check_names(x.dtype.names)
        self.n_rows = int(x.shape[0])

    def _load(self, name: str):
        import numpy as np

        col = self._frame[name]
        kind = col.dtype.kind
        if kind == "f":
            miss = np.isnan(col)
        elif kind in "mM":
            miss = np.isnat(col)
        elif kind == "O":
            miss = np.array([_is_missing_scalar(v) for v in col], dtype=bool)
        else:
            miss = np.zeros(len(col), dtype=bool)
        if kind in "biuf":
            return col, miss
        vals = np.empty(len(col), dtype=object)
        vals[:] = list(col)
        return vals, miss


def adapt(x: Any) -> FrameAdapter:
    """Choose an adapter from the type of ``x`` without importing frame libraries."""
    if isinstance(x, FrameAdapter):
        return x
    mod = type(x).__module__ or ""
    if mod.startswith("pandas"):
        if type(x).__name__ != "DataFrame":
            raise TypeError("expected a pandas DataFrame, got %s" % type(x).__name__)
        return PandasAdapter(x)
    if mod.startswith("polars"):
        if type(x).__name__ not in ("DataFrame", "LazyFrame"):
            raise TypeError("expected a polars DataFrame, got %s" % type(x).__name__)
        return PolarsAdapter(x)
    if mod.startswith("numpy"):
        return NumpyAdapter(x)
    if hasattr(x, "__dataframe__"):
        try:
            import pandas as pd
        except ImportError as e:  # pragma: no cover
            raise TypeError("objects with __dataframe__ need pandas installed") from e
        return PandasAdapter(pd.api.interchange.from_dataframe(x))
    raise TypeError(
        "clintable() needs a pandas or polars DataFrame or a numpy structured array; got %s"
        % type(x).__name__
    )


def is_frame(x: Any) -> bool:
    mod = type(x).__module__ or ""
    return (mod.startswith("pandas") or mod.startswith("polars")) and type(x).__name__ == "DataFrame"


__all__ = ["FrameAdapter", "PandasAdapter", "PolarsAdapter", "NumpyAdapter", "adapt", "value_text"]
