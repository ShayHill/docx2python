"""Text moved with Track Changes is extracted once, at its destination."""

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


def _run(text: str) -> str:
    return f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r>'


def test_moved_text_appears_once() -> None:
    body = (
        f'<w:p><w:moveFrom w:id="3">{_run("moved")}</w:moveFrom>{_run(" x ")}'
        f'<w:moveTo w:id="4">{_run("moved")}</w:moveTo></w:p>'
    )
    with docx2python(_docx(body)) as content:
        assert content.text == " x moved"


def test_comment_range_starting_in_moved_text_does_not_raise() -> None:
    body = (
        '<w:p><w:moveFrom w:id="3"><w:commentRangeStart w:id="0"/>'
        f"{_run('moved')}</w:moveFrom>{_run(' x ')}"
        '<w:commentRangeEnd w:id="0"/></w:p>'
    )
    with docx2python(_docx(body)) as content:
        assert content.text == " x "
        _ = content.comments


def test_comment_range_ending_in_moved_text_does_not_raise() -> None:
    body = (
        f'<w:p><w:commentRangeStart w:id="0"/>{_run(" x ")}'
        f'<w:moveFrom w:id="3">{_run("moved")}'
        '<w:commentRangeEnd w:id="0"/></w:moveFrom></w:p>'
    )
    with docx2python(_docx(body)) as content:
        assert content.text == " x "
        _ = content.comments
