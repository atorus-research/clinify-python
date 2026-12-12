"""Schema validation of the written parts (spec 06 §6.13, 09 §9.2).

Needs the Transitional XML schemas shipped with ECMA-376 Part 4
(``OfficeOpenXML-XMLSchema-Transitional.zip``), extracted to a folder named by the
environment variable ``CLINIFY_OOXML_SCHEMAS``, and lxml.  Skipped otherwise.
"""

import os
import pathlib

import pytest

from cases import BUILDERS, CASE_PAGE
from docx_util import parts, write

SCHEMAS = os.environ.get("CLINIFY_OOXML_SCHEMAS")


@pytest.mark.skipif(not SCHEMAS, reason="CLINIFY_OOXML_SCHEMAS not set")
def test_parts_validate(inputs_dir):
    etree = pytest.importorskip("lxml.etree")
    folder = pathlib.Path(SCHEMAS)
    wml = etree.XMLSchema(etree.parse(str(next(folder.rglob("wml.xsd")))))
    for name, build in BUILDERS.items():
        p = parts(write(build(inputs_dir), CASE_PAGE))
        for part in ("word/document.xml", "word/header1.xml", "word/footer1.xml", "word/styles.xml", "word/settings.xml"):
            doc = etree.fromstring(p[part])
            assert wml.validate(doc), (name, part, wml.error_log)
