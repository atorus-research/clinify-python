"""Flag and row-index vectors, with numpy as an optional fast path.

numpy is optional, like pandas and polars (answer to Q-4 by the R clinify maintainer).  When
numpy can be imported, the operations below are vectorised with it (spec 04 §4.8, 08); without
it they run as plain Python over lists.  Both branches give the same values, so the documents
written are the same either way.

Inputs may be numpy arrays or Python sequences in either branch: a pandas column always
arrives as a numpy array (pandas needs numpy), even when the fallback is forced for testing.

Setting the environment variable ``CLINIFY_NO_NUMPY=1`` before import, or calling
``use_numpy(False)``, forces the plain-Python branch (used by the tests and timings).
"""

from __future__ import annotations

import numbers
import os
from typing import Any, Optional, Sequence


def _import_numpy():
    if os.environ.get("CLINIFY_NO_NUMPY", "").strip() not in ("", "0"):
        return None
    try:
        import numpy
    except ImportError:
        return None
    return numpy


np = _import_numpy()


def use_numpy(enabled: bool) -> bool:
    """Turn the numpy branch on (when numpy is installed) or off; returns the previous state."""
    global np
    before = np is not None
    np = _import_numpy() if enabled else None
    return before


def numpy_enabled() -> bool:
    return np is not None


# ---------------------------------------------------------------------------
# type tests that never import numpy


def _from_numpy(x: Any) -> bool:
    return (type(x).__module__ or "").split(".")[0] == "numpy"


def is_array(x: Any) -> bool:
    """A numpy ndarray (tested by type, without importing numpy)."""
    return _from_numpy(x) and type(x).__name__ == "ndarray"


def is_bool(x: Any) -> bool:
    """A Python bool or a numpy boolean scalar."""
    if isinstance(x, bool):
        return True
    return _from_numpy(x) and getattr(getattr(x, "dtype", None), "kind", "") == "b" and getattr(x, "ndim", 1) == 0


def is_integer(x: Any) -> bool:
    """An integer that is not a boolean (Python int or numpy integer scalar)."""
    return isinstance(x, numbers.Integral) and not is_bool(x)


def to_list(x: Any) -> list:
    """Plain Python list of the items of an array, Series-like object or sequence."""
    if hasattr(x, "tolist"):
        return x.tolist()
    return list(x)


# ---------------------------------------------------------------------------
# flag vectors


def falses(n: int):
    if np is not None:
        return np.zeros(n, dtype=bool)
    return [False] * n


def changed(raw: Sequence, missing: Sequence) -> Any:
    """True at row i when rows i-1 and i are both non-missing and differ (row 0: False)."""
    if np is not None:
        miss = np.asarray(missing, dtype=bool)
        n = len(miss)
        out = np.zeros(n, dtype=bool)
        if n > 1:
            a = raw if is_array(raw) else _object_array(raw)
            ne = a[1:] != a[:-1]
            if not is_array(ne):  # pragma: no cover - defensive (comparison not elementwise)
                ne = np.array([x != y for x, y in zip(a[1:], a[:-1])], dtype=bool)
            out[1:] = (~miss[1:]) & (~miss[:-1]) & np.asarray(ne, dtype=bool)
        return out
    vals = to_list(raw)
    miss = [bool(m) for m in to_list(missing)]
    out = [False] * len(miss)
    for i in range(1, len(miss)):
        if not miss[i] and not miss[i - 1] and bool(vals[i] != vals[i - 1]):
            out[i] = True
    return out


def notempty(raw: Sequence, missing: Sequence) -> Any:
    """True at row i when the value is neither missing nor the empty string."""
    if np is not None:
        a = np.asarray(raw) if is_array(raw) else _object_array(raw)
        miss = np.asarray(missing, dtype=bool)
        if a.dtype.kind == "O":
            empty = np.fromiter((isinstance(v, str) and v == "" for v in a), dtype=bool, count=len(a))
        elif a.dtype.kind in "US":
            empty = a == a.dtype.type()
        else:
            empty = np.zeros(len(miss), dtype=bool)
        return ~miss & ~empty
    vals = to_list(raw)
    return [not m and not (isinstance(v, (str, bytes)) and len(v) == 0) for v, m in zip(vals, to_list(missing))]


def with_first(flags: Any) -> Any:
    """A copy of ``flags`` with element 0 set (when there is one)."""
    out = flags.copy() if is_array(flags) else list(flags)
    if len(out):
        out[0] = True
    return out


def either(a: Any, b: Any) -> Any:
    """Elementwise OR of two flag vectors of equal length."""
    if np is not None:
        return np.asarray(a, dtype=bool) | np.asarray(b, dtype=bool)
    return [bool(x) or bool(y) for x, y in zip(a, b)]


def true_positions(flags: Any) -> list[int]:
    if np is not None:
        return np.flatnonzero(np.asarray(flags, dtype=bool)).tolist()
    return [i for i, f in enumerate(flags) if f]


def last_true_index(flags: Any) -> Any:
    """For each i, the largest j <= i with ``flags[j]`` set, or -1 when there is none."""
    if np is not None:
        f = np.asarray(flags, dtype=bool)
        if not len(f):
            return np.zeros(0, dtype=np.int64)
        return np.maximum.accumulate(np.where(f, np.arange(len(f)), -1))
    out = []
    last = -1
    for i, f in enumerate(flags):
        if f:
            last = i
        out.append(last)
    return out


# ---------------------------------------------------------------------------
# row indices


def index_run(start: int, stop: int) -> Any:
    """Row indices ``start .. stop-1``: an int64 array with numpy, else a ``range``."""
    if np is not None:
        return np.arange(start, stop, dtype=np.int64)
    return range(start, stop)


def object_column(values: Sequence) -> Any:
    """A column of Python objects: a 1-d object array with numpy, else a list."""
    if np is not None:
        return _object_array(values)
    return list(values)


def flag_column(values: Sequence) -> Any:
    if np is not None:
        return np.asarray(values, dtype=bool)
    return [bool(v) for v in values]


def _object_array(values: Sequence):
    vals = to_list(values) if not isinstance(values, list) else values
    out = np.empty(len(vals), dtype=object)
    out[:] = vals  # element by element, so tuples stay single items
    return out


def same_indices(a: Optional[Sequence], b: Optional[Sequence]) -> bool:
    if a is None or b is None:
        return a is b
    return [int(i) for i in a] == [int(i) for i in b]


__all__ = [
    "use_numpy", "numpy_enabled", "is_array", "is_bool", "is_integer", "to_list", "falses", "changed",
    "notempty", "with_first", "either", "true_positions", "last_true_index", "index_run",
    "object_column", "flag_column", "same_indices",
]
