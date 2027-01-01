"""A paragraph with ``<w:numId w:val="0"/>`` is not a list item.

Word writes numId 0 where the numbering of a paragraph style has been removed from a
paragraph. LibreOffice can write it for paragraphs which are not in a list.
"""

from __future__ import annotations

import io
import zipfile

import pytest

from docx2python import docx2python
from tests.conftest import RESOURCES

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006"


def _docx(body: str) -> io.BytesIO:
    """Build a minimal docx file, with one numbered list, around a document body."""
    files = {
        "[Content_Types].xml": (
            f'<Types xmlns="{_PKG}/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/></Types>'
        ),
        "_rels/.rels": (
            f'<Relationships xmlns="{_PKG}/relationships"><Relationship Id="rId1" '
            f'Type="{_R}/officeDocument" Target="word/document.xml"/></Relationships>'
        ),
        "word/_rels/document.xml.rels": (
            f'<Relationships xmlns="{_PKG}/relationships"><Relationship Id="rId1" '
            f'Type="{_R}/numbering" Target="numbering.xml"/></Relationships>'
        ),
        "word/numbering.xml": (
            f'<w:numbering xmlns:w="{_W}"><w:abstractNum w:abstractNumId="0">'
            '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/></w:lvl>'
            '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
            "</w:numbering>"
        ),
        "word/document.xml": (
            f'<w:document xmlns:w="{_W}" xmlns:r="{_R}">'
            f"<w:body>{body}</w:body></w:document>"
        ),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer


def _par(text: str, numId: int) -> str:
    return (
        f'<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{numId}"/></w:numPr>'
        f"</w:pPr><w:r><w:t>{text}</w:t></w:r></w:p>"
    )


def test_numbering_removed() -> None:
    """The paragraph has no bullet, and the list around it continues."""
    body = _par("one", 1) + _par("not in list", 0) + _par("two", 1)
    with docx2python(_docx(body)) as content:
        assert content.body == [[[["1)\tone", "not in list", "2)\ttwo"]]]]
        pars = content.body_pars[0][0][0]
        assert [x.list_position for x in pars] == [("1", [1]), (None, []), ("1", [2])]


def test_libreoffice_conversion() -> None:
    """The cells of a table do not start with a bullet."""
    with (
        docx2python(RESOURCES / "libreoffice_conversion.docx") as content,
        pytest.warns(
            UserWarning,
            match="chineseCountingThousand numbering format not implemented",
        ),
    ):
        rows = [row for table in content.body for row in table]
    assert [["序号"], ["岗位"], ["人数"], ["备注"]] in rows
