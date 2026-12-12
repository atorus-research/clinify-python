"""Performance budgets (spec 08 §8.6, 09 §9.5).  Marked slow; CI machines may use a factor of 2.

The budgets apply with numpy installed.  Without numpy (answer to Q-4) the same tests run and
print their timings, which are recorded in IMPLEMENTER_LOG.md, but the budgets are not asserted.
"""

import io
import os
import time
import tracemalloc

import pytest

import clinify as c
from clinify import _vec
from cases import build_listing
from perfdata import listing_frame

FACTOR = float(os.environ.get("CLINIFY_PERF_FACTOR", "2"))
pytestmark = pytest.mark.slow


def _listing(df, max_rows=20):
    return build_listing(None, data=df).clin_page_by(max_rows=max_rows)


def _time_write(ct):
    t0 = time.perf_counter()
    c.write_clindoc(ct, io.BytesIO())
    return time.perf_counter() - t0


def _budget(what, seconds, limit):
    mode = "numpy" if _vec.numpy_enabled() else "plain Python"
    print("timing [%s] %s: %.3f s (budget %.2f s)" % (mode, what, seconds, limit))
    if _vec.numpy_enabled():
        assert seconds < limit, (what, seconds)


def test_listing_case_budget(inputs_dir):
    ct = build_listing(inputs_dir)
    _budget("listing case", _time_write(ct), 0.5 * FACTOR)


def test_perf_10k_rows():
    df = listing_frame(10_000)
    ct = _listing(df)
    assert len(ct.pages()) == 800
    tracemalloc.start()
    t = _time_write(ct)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    _budget("10,000 rows / 800 pages", t, 5 * FACTOR)
    print("peak traced memory %.1f MB" % (peak / 2**20))
    assert peak < 100 * 2**20, peak


def test_perf_10k_pages():
    ct = _listing(listing_frame(10_000), max_rows=1)
    assert len(ct.pages()) == 10_000
    _budget("10,000 pages", _time_write(ct), 5 * FACTOR)


def test_linearity():
    """Fit time = a + b * pages over 1k-10k pages; every residual within 25 % (09 §9.5)."""
    sizes = [1000, 2000, 5000, 10000]
    times = []
    for n in sizes:
        ct = _listing(listing_frame(n), max_rows=1)
        _time_write(ct)  # warm caches of the frame
        times.append(min(_time_write(ct) for _ in range(2)))
    k = len(sizes)
    mx, my = sum(sizes) / k, sum(times) / k
    b = sum((x - mx) * (y - my) for x, y in zip(sizes, times)) / sum((x - mx) ** 2 for x in sizes)
    a = my - b * mx
    resid = [abs(y - (a + b * x)) / (a + b * x) for x, y in zip(sizes, times)]
    print("times (s):", [round(t, 4) for t in times], "fit a=%.4f s, b=%.3f ms/page" % (a, b * 1000),
          "residuals:", [round(r, 3) for r in resid])
    if _vec.numpy_enabled():
        assert max(resid) < 0.25 * (FACTOR if FACTOR > 1 else 1), resid
