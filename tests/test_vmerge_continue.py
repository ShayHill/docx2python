"""Cells with ``<w:vMerge w:val="continue"/>`` are part of a vertically merged cell.

This is the same as ``<w:vMerge/>``, which is what Word writes. LibreOffice writes the
value.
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


def _cell(text: str, tcPr: str = "") -> str:
    return (
        f"<w:tc><w:tcPr>{tcPr}</w:tcPr><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:tc>"
    )


@pytest.mark.parametrize("continued", ["<w:vMerge/>", '<w:vMerge w:val="continue"/>'])
def test_vertically_merged_cells(continued: str) -> None:
    restart = '<w:vMerge w:val="restart"/>'
    body = (
        f"<w:tbl><w:tr>{_cell('fruit', restart)}{_cell('apple')}</w:tr>"
        f"<w:tr>{_cell('', continued)}{_cell('pear')}</w:tr>"
        f"<w:tr>{_cell('', restart)}{_cell('leek')}</w:tr></w:tbl>"
    )
    with docx2python(_docx(body)) as content:
        assert content.body == [
            [[["fruit"], ["apple"]], [["fruit"], ["pear"]], [[""], ["leek"]]]
        ]
    with docx2python(_docx(body), duplicate_merged_cells=False) as content:
        assert content.body == [
            [[["fruit"], ["apple"]], [[""], ["pear"]], [[""], ["leek"]]]
        ]


def test_libreoffice_conversion() -> None:
    """The cell to the left of these two rows is one merged cell."""
    with (
        docx2python(RESOURCES / "libreoffice_conversion.docx") as content,
        pytest.warns(
            UserWarning,
            match="chineseCountingThousand numbering format not implemented",
        ),
    ):
        rows = [row for table in content.body for row in table]
    names = [row[0] for row in rows if len(row) > 1 and row[1] == ["帐  号"]]
    assert names == [["开户银行"]]
