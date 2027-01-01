"""A hyperlink is extracted as one run, wherever comments start or end inside it."""

from __future__ import annotations

import io
import zipfile

import pytest

from docx2python import docx2python

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006"

_BEG = '<w:commentRangeStart w:id="0"/>'
_END = '<w:commentRangeEnd w:id="0"/>'
_LINK = '<a href="http://example.com">our site</a>'


def _docx(paragraph: str) -> io.BytesIO:
    """Build a minimal docx file with one paragraph and two comments."""
    comments = "".join(
        (
            f'<w:comment w:id="{id_}" w:author="Ann" w:date="2026-01-01T00:00:00Z">'
            f"<w:p>{_run(text)}</w:p></w:comment>"
        )
        for id_, text in enumerate(["which site?", "really?"])
    )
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
            f'Type="{_R}/hyperlink" Target="http://example.com" '
            'TargetMode="External"/><Relationship Id="rId2" '
            f'Type="{_R}/comments" Target="comments.xml"/></Relationships>'
        ),
        "word/comments.xml": (
            f'<w:comments xmlns:w="{_W}" xmlns:r="{_R}">{comments}</w:comments>'
        ),
        "word/document.xml": (
            f'<w:document xmlns:w="{_W}" xmlns:r="{_R}">'
            f"<w:body><w:p>{paragraph}</w:p></w:body></w:document>"
        ),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer


def _run(text: str, properties: str = "") -> str:
    return f'<w:r>{properties}<w:t xml:space="preserve">{text}</w:t></w:r>'


def _link(content: str) -> str:
    return f'<w:hyperlink r:id="rId1">{content}</w:hyperlink>'


@pytest.mark.parametrize(
    ("before", "link", "after", "reference"),
    [
        ("", _run("our ") + _BEG + _run("site") + _END, "", _LINK),
        ("", _run("our ") + _BEG + _run("site"), _END, f"{_LINK} now"),
        (_BEG, _run("our ") + _END + _run("site"), "", f"see {_LINK}"),
        (
            "",
            f'{_run("our ")}<w:ins w:id="9">{_BEG}{_run("site")}{_END}</w:ins>',
            "",
            _LINK,
        ),
    ],
    ids=["inside", "starts inside", "ends inside", "inside an insertion"],
)
def test_comment_on_part_of_link(
    before: str, link: str, after: str, reference: str
) -> None:
    paragraph = (
        f"{before}{_run('see ')}{_link(link)}{_run(' now')}{after}"
        '<w:commentRangeStart w:id="1"/>'
        f"{_run('!')}"
        '<w:commentRangeEnd w:id="1"/>'
    )
    with docx2python(_docx(paragraph)) as content:
        assert content.text == f"see {_LINK} now!"
        assert [(x[0], x[3]) for x in content.comments] == [
            (reference, "which site?"),
            ("!", "really?"),
        ]


def test_link_with_formatted_part_stays_in_one_paragraph() -> None:
    link = _link(_run("our ") + _run("site", "<w:rPr><w:b/></w:rPr>"))
    with docx2python(_docx(link), html=True) as content:
        assert content.text == '<a href="http://example.com">our <b>site</b></a>'
