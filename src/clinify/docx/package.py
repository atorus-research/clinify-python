"""The ZIP package: fixed parts and the streamed ``word/document.xml`` (spec 06 §6.1, 08 §8.2)."""

from __future__ import annotations

import datetime as _dt
import io
import zipfile
from typing import BinaryIO, Optional

from .xml import DECL, attr

FIXED_TIME = (1980, 1, 1, 0, 0, 0)
CT_MAIN = "application/vnd.openxmlformats-officedocument.wordprocessingml"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"

CONTENT_TYPES = (
    DECL
    + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="' + CT_MAIN + '.document.main+xml"/>'
    '<Override PartName="/word/styles.xml" ContentType="' + CT_MAIN + '.styles+xml"/>'
    '<Override PartName="/word/settings.xml" ContentType="' + CT_MAIN + '.settings+xml"/>'
    '<Override PartName="/word/header1.xml" ContentType="' + CT_MAIN + '.header+xml"/>'
    '<Override PartName="/word/footer1.xml" ContentType="' + CT_MAIN + '.footer+xml"/>'
    '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
    "</Types>"
)

PACKAGE_RELS = (
    DECL
    + '<Relationships xmlns="' + PKG_REL + '">'
    '<Relationship Id="rId1" Type="' + REL + '/officeDocument" Target="word/document.xml"/>'
    '<Relationship Id="rId2" Type="' + PKG_REL + '/metadata/core-properties" Target="docProps/core.xml"/>'
    "</Relationships>"
)

DOCUMENT_RELS = (
    DECL
    + '<Relationships xmlns="' + PKG_REL + '">'
    '<Relationship Id="rIdS1" Type="' + REL + '/styles" Target="styles.xml"/>'
    '<Relationship Id="rIdS2" Type="' + REL + '/settings" Target="settings.xml"/>'
    '<Relationship Id="rIdH1" Type="' + REL + '/header" Target="header1.xml"/>'
    '<Relationship Id="rIdF1" Type="' + REL + '/footer" Target="footer1.xml"/>'
    "</Relationships>"
)


def core_xml(title: Optional[str], now: Optional[_dt.datetime] = None) -> str:
    now = now or _dt.datetime.now(_dt.timezone.utc)
    stamp = now.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    t = "<dc:title>%s</dc:title>" % attr(title) if title else ""
    return (
        DECL
        + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"'
        ' xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"'
        ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        + t
        + '<dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created>' % stamp
        + '<dcterms:modified xsi:type="dcterms:W3CDTF">%s</dcterms:modified>' % stamp
        + "</cp:coreProperties>"
    )


def _info(name: str, level: int) -> zipfile.ZipInfo:
    zi = zipfile.ZipInfo(name, date_time=FIXED_TIME)
    zi.compress_type = zipfile.ZIP_DEFLATED if level > 0 else zipfile.ZIP_STORED
    if hasattr(zi, "compress_level"):
        zi.compress_level = level
    else:  # Python < 3.13
        zi._compresslevel = level
    zi.external_attr = 0o644 << 16
    return zi


class Package:
    """Writes the parts in the order of 06 §6.1; ``document.xml`` is streamed."""

    FLUSH = 1 << 20

    def __init__(self, fh: BinaryIO, compresslevel: int = 6):
        self.level = compresslevel
        self.zf = zipfile.ZipFile(fh, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=compresslevel or None)

    def write_part(self, name: str, text: str) -> None:
        self.zf.writestr(_info(name, self.level), text.encode("utf-8"))

    def open_stream(self, name: str) -> "PartStream":
        return PartStream(self.zf.open(_info(name, self.level), "w", force_zip64=True), self.FLUSH)

    def close(self) -> None:
        self.zf.close()


class PartStream:
    """Collects ``str`` pieces and flushes UTF-8 bytes about every megabyte."""

    def __init__(self, raw: io.RawIOBase, flush_at: int):
        self.raw = raw
        self.buf: list[str] = []
        self.size = 0
        self.flush_at = flush_at

    def write(self, s: str) -> None:
        self.buf.append(s)
        self.size += len(s)
        if self.size >= self.flush_at:
            self.flush()

    def flush(self) -> None:
        if self.buf:
            self.raw.write("".join(self.buf).encode("utf-8"))
            self.buf = []
            self.size = 0

    def close(self) -> None:
        self.flush()
        self.raw.close()
