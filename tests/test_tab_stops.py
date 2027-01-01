"""The definition of a tab stop is not a tab character.

``w:tab`` is a tab character in a run, and the position of a tab stop in ``w:tabs``.
"""

from __future__ import annotations

import io
import zipfile

from docx2python import docx2python

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006"


def _docx(body: str) -> io.BytesIO:
    """Build a minimal docx file around a document body."""
    files = {
        "[Content_Types].xml": (
            f'<Types xmlns="{_PKG}/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/></Types>'
        ),
        "_rels/.rels": (
            f'<Relationships xmlns="{_PKG}/relationships"><Relationship Id="rId1" '
            f'Type="{_R}/officeDocument" Target="word/document.xml"/></Relationships>'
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


def test_tab_stops_are_not_text() -> None:
    body = (
        "<w:p><w:pPr><w:tabs>"
        '<w:tab w:val="left" w:pos="2880"/><w:tab w:val="right" w:pos="9000"/>'
        "</w:tabs></w:pPr>"
        "<w:r><w:t>Apples</w:t></w:r>"
        "<w:r><w:tab/></w:r>"
        "<w:r><w:t>2.50</w:t></w:r></w:p>"
    )
    with docx2python(_docx(body)) as content:
        assert content.text == "Apples\t2.50"
