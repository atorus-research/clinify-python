"""XML text helpers: escaping and fixed markup (spec 06)."""

from __future__ import annotations

import re

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
NS = 'xmlns:w="%s" xmlns:r="%s"' % (W_NS, R_NS)

# Characters not allowed in XML 1.0 (C0 controls other than tab, LF, CR; U+FFFE/U+FFFF; lone surrogates).
_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f￾￿\ud800-\udfff]")


def clean(s: str) -> str:
    return _BAD.sub("", s)


def esc(s: str) -> str:
    """Escape element text."""
    s = clean(s)
    if "&" in s:
        s = s.replace("&", "&amp;")
    if "<" in s:
        s = s.replace("<", "&lt;")
    if ">" in s:
        s = s.replace(">", "&gt;")
    return s


def attr(s: str) -> str:
    """Escape an attribute value (always written in double quotes)."""
    return esc(s).replace('"', "&quot;")


class EscapeCache:
    """Escape each distinct text once (08 §8.3)."""

    def __init__(self):
        self._d: dict[str, str] = {}

    def __call__(self, s: str) -> str:
        r = self._d.get(s)
        if r is None:
            r = esc(s)
            if len(self._d) < 200_000:
                self._d[s] = r
        return r
