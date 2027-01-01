"""Formatting that is turned off is not exported as html.

Word writes, e.g., ``<w:b w:val="0"/>`` for text which is not bold in a bold paragraph
style. LibreOffice writes such elements for text which was never bold.
"""

from __future__ import annotations

import io
import zipfile

import pytest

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


def _run(text: str, rPr: str) -> str:
    return f"<w:r><w:rPr>{rPr}</w:rPr><w:t>{text}</w:t></w:r>"


@pytest.mark.parametrize(
    "rPr",
    [
        '<w:b w:val="0"/>',
        '<w:b w:val="false"/>',
        '<w:i w:val="0"/>',
        '<w:strike w:val="off"/>',
        '<w:smallCaps w:val="0"/>',
        '<w:caps w:val="0"/>',
        '<w:u w:val="none"/>',
        '<w:vertAlign w:val="baseline"/>',
        '<w:highlight w:val="none"/>',
        '<w:color w:val="auto"/>',
    ],
)
def test_turned_off(rPr: str) -> None:
    """There are no html tags for the plain run, and the next run is bold."""
    body = f"<w:p>{_run('plain', rPr)}{_run('bold', '<w:b/>')}</w:p>"
    with docx2python(_docx(body), html=True) as content:
        assert content.body_runs == [[[[["plain", "<b>bold</b>"]]]]]


@pytest.mark.parametrize(
    ("rPr", "expect"),
    [
        ("<w:b/>", "<b>text</b>"),
        ('<w:b w:val="1"/>', "<b>text</b>"),
        ('<w:i w:val="true"/>', "<i>text</i>"),
        ('<w:u w:val="single"/>', "<u>text</u>"),
        ('<w:vertAlign w:val="superscript"/>', "<sup>text</sup>"),
    ],
)
def test_turned_on(rPr: str, expect: str) -> None:
    with docx2python(_docx(f"<w:p>{_run('text', rPr)}</w:p>"), html=True) as content:
        assert content.body == [[[[expect]]]]
