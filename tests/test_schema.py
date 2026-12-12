"""Schema validation of the written parts (spec 06 §6.13, 09 §9.2).

Needs lxml and the Transitional XML schemas of ECMA-376 Part 4
(``OfficeOpenXML-XMLSchema-Transitional.zip``), extracted unmodified to a folder named by the
environment variable ``CLINIFY_OOXML_SCHEMAS``.  Several folders may be given, separated by
``os.pathsep`` (for example the Part 4 folder and the Part 2 packaging schemas).  Skipped when
the variable is unset.  No network access is used.

Every XML part of the three case documents is matched to a schema by the namespace of its root
element.  The WordprocessingML parts (``word/*.xml``) must validate against ``wml.xsd``.  Parts
whose namespace has no schema in the folders (the packaging parts ``[Content_Types].xml``,
``*.rels`` and ``docProps/core.xml`` are defined in ECMA-376 Part 2, not Part 4) are listed in the
test output as not validated.

The Part 4 schemas import the namespace ``http://www.w3.org/XML/1998/namespace`` without a
``schemaLocation``, which libxml2 cannot resolve.  ``SchemaLoader`` reads each schema file through
an lxml resolver and, in memory only, points every such import at a small declaration of the
``xml:`` attributes (``LOCAL_XML_XSD`` below), written for this test from the XML 1.0
Recommendation's definition of ``xml:space`` and ``xml:lang``.  The files on disk are unchanged.
"""

import os
import pathlib
import warnings

import pytest

from cases import BUILDERS, CASE_PAGE
from docx_util import parts, write

SCHEMAS = os.environ.get("CLINIFY_OOXML_SCHEMAS")
XS = "http://www.w3.org/2001/XMLSchema"
XML_NS = "http://www.w3.org/XML/1998/namespace"
WML_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
LOCAL_XML_URL = "clinify-local:xml-namespace.xsd"

# The attributes of the xml: namespace, as XML 1.0 (§2.10, §2.12) and XML Base define them.
LOCAL_XML_XSD = b"""<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"
           targetNamespace="http://www.w3.org/XML/1998/namespace">
  <xs:attribute name="space">
    <xs:simpleType>
      <xs:restriction base="xs:NCName">
        <xs:enumeration value="default"/>
        <xs:enumeration value="preserve"/>
      </xs:restriction>
    </xs:simpleType>
  </xs:attribute>
  <xs:attribute name="lang" type="xs:string"/>
  <xs:attribute name="base" type="xs:anyURI"/>
  <xs:attribute name="id" type="xs:ID"/>
</xs:schema>
"""


class SchemaLoader:
    """Compile XSD files offline, resolving location-less imports of the xml: namespace."""

    def __init__(self, folders):
        from lxml import etree

        self.etree = etree
        self.folders = [pathlib.Path(f) for f in folders]
        loader = self

        class _Resolver(etree.Resolver):
            def resolve(self, url, pubid, context):
                if url == LOCAL_XML_URL:
                    return self.resolve_string(LOCAL_XML_XSD, context, base_url=LOCAL_XML_URL)
                path = loader._local_path(url)
                if path is None:
                    return None  # left to libxml2, which has network access switched off
                return self.resolve_string(loader._patched(path), context, base_url=path.as_uri())

        self.parser = etree.XMLParser(no_network=True, resolve_entities=False)
        self.parser.resolvers.add(_Resolver())
        self._by_ns = None

    def _local_path(self, url):
        if url.startswith("file:"):
            from urllib.parse import unquote, urlparse

            p = pathlib.Path(unquote(urlparse(url).path))
        elif "://" in url:
            return None
        else:
            p = pathlib.Path(url)
        return p if p.is_file() else None

    def _patched(self, path):
        """The schema's bytes, with location-less xml: imports given the local declaration."""
        tree = self.etree.parse(str(path), self.etree.XMLParser(no_network=True, resolve_entities=False))
        for imp in tree.getroot().iter("{%s}import" % XS):
            if imp.get("namespace") == XML_NS and not imp.get("schemaLocation"):
                imp.set("schemaLocation", LOCAL_XML_URL)
        return self.etree.tostring(tree, xml_declaration=True, encoding="UTF-8")

    def namespaces(self):
        """Target namespace -> schema file, over every .xsd in the folders (first one wins)."""
        if self._by_ns is None:
            self._by_ns = {}
            for folder in self.folders:
                for path in sorted(folder.rglob("*.xsd")):
                    try:
                        root = self.etree.parse(str(path)).getroot()
                    except self.etree.XMLSyntaxError:
                        continue
                    ns = root.get("targetNamespace")
                    if ns:
                        self._by_ns.setdefault(ns, path.resolve())
        return self._by_ns

    def compile(self, path):
        path = pathlib.Path(path).resolve()
        doc = self.etree.fromstring(self._patched(path), self.parser, base_url=path.as_uri())
        return self.etree.XMLSchema(self.etree.ElementTree(doc))


# -- the loader itself, checked on a small schema set built here (runs without the real schemas)


def test_loader_resolves_xml_namespace_import(tmp_path):
    etree = pytest.importorskip("lxml.etree")
    (tmp_path / "sub").mkdir()
    (tmp_path / "main.xsd").write_text(
        '<xs:schema xmlns:xs="%s" xmlns:b="urn:b" targetNamespace="urn:a" elementFormDefault="qualified">'
        '<xs:import namespace="urn:b" schemaLocation="sub/b.xsd"/>'  # read first, so b.xsd's own
        '<xs:import namespace="%s"/>'  # location-less import of xml: is the one resolved first
        '<xs:element name="doc"><xs:complexType><xs:sequence><xs:element ref="b:t"/></xs:sequence>'
        '<xs:attribute ref="xml:lang"/></xs:complexType></xs:element></xs:schema>' % (XS, XML_NS)
    )
    (tmp_path / "sub" / "b.xsd").write_text(
        '<xs:schema xmlns:xs="%s" targetNamespace="urn:b" elementFormDefault="qualified">'
        '<xs:import namespace="%s"/>'
        '<xs:element name="t"><xs:complexType><xs:simpleContent><xs:extension base="xs:string">'
        '<xs:attribute ref="xml:space"/></xs:extension></xs:simpleContent></xs:complexType></xs:element>'
        "</xs:schema>" % (XS, XML_NS)
    )
    before = {p: p.read_bytes() for p in tmp_path.rglob("*.xsd")}
    with pytest.raises(etree.XMLSchemaParseError):  # what the coordinator saw without the fix
        etree.XMLSchema(etree.parse(str(tmp_path / "main.xsd")))
    loader = SchemaLoader([tmp_path])
    assert set(loader.namespaces()) == {"urn:a", "urn:b"}
    schema = loader.compile(loader.namespaces()["urn:a"])
    good = etree.fromstring('<doc xmlns="urn:a" xmlns:b="urn:b" xml:lang="en"><b:t xml:space="preserve"> x</b:t></doc>')
    bad = etree.fromstring('<doc xmlns="urn:a" xmlns:b="urn:b"><b:t xml:space="keep">x</b:t></doc>')
    assert schema.validate(good), schema.error_log
    assert not schema.validate(bad)
    assert {p: p.read_bytes() for p in tmp_path.rglob("*.xsd")} == before  # files untouched


# -- the written documents against the ECMA-376 schemas


@pytest.fixture(scope="module")
def loader():
    if not SCHEMAS:
        pytest.skip("CLINIFY_OOXML_SCHEMAS not set")
    pytest.importorskip("lxml.etree")
    return SchemaLoader([f for f in SCHEMAS.split(os.pathsep) if f])


@pytest.mark.skipif(not SCHEMAS, reason="CLINIFY_OOXML_SCHEMAS not set")
def test_parts_validate(inputs_dir, loader):
    etree = loader.etree
    by_ns = loader.namespaces()
    assert WML_NS in by_ns, "wml.xsd not found under CLINIFY_OOXML_SCHEMAS"
    compiled = {}
    unvalidated = set()
    checked = 0
    for name, build in BUILDERS.items():
        for part, data in sorted(parts(write(build(inputs_dir), CASE_PAGE)).items()):
            doc = etree.fromstring(data)
            ns = etree.QName(doc).namespace
            if ns not in by_ns:
                assert not part.startswith("word/") or part.endswith(".rels"), (part, ns)
                unvalidated.add("%s (%s)" % (part, ns))
                continue
            if ns not in compiled:
                try:
                    compiled[ns] = loader.compile(by_ns[ns])
                except etree.XMLSchemaParseError as e:
                    if ns == WML_NS:
                        raise
                    compiled[ns] = None
                    warnings.warn("schema for %s could not be compiled offline: %s" % (ns, e))
            schema = compiled[ns]
            if schema is None:
                unvalidated.add("%s (%s, schema not compiled)" % (part, ns))
                continue
            assert schema.validate(doc), (name, part, str(schema.error_log))
            checked += 1
    assert checked >= 15  # 5 WordprocessingML parts x 3 cases at least
    print("validated %d parts; not validated (no schema in the folders): %s" % (checked, sorted(unvalidated)))
