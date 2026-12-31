"""Extract every comment, also where a comment has no range or no date.

A comment at a point in the text has a ``w:commentReference``, but no
``w:commentRangeStart`` and ``w:commentRangeEnd``. The date of a comment is optional.
"""

from __future__ import annotations

import io
import zipfile

from docx2python import docx2python

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006"


def _docx(body: str, comments: str) -> io.BytesIO:
    """Build a minimal docx file around a document body and its comments."""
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
            f'Type="{_R}/comments" Target="comments.xml"/></Relationships>'
        ),
        "word/comments.xml": (
            f'<w:comments xmlns:w="{_W}" xmlns:r="{_R}">{comments}</w:comments>'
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


_DATE = "2027-01-01T10:00:00Z"


def _run(text: str) -> str:
    return f"<w:r><w:t>{text}</w:t></w:r>"


def _comment(id_: int, text: str, attribs: str = f'w:date="{_DATE}"') -> str:
    return (
        f'<w:comment w:id="{id_}" w:author="Ann" {attribs}>'
        f"<w:p>{_run(text)}</w:p></w:comment>"
    )


def _reference(id_: int) -> str:
    return f'<w:r><w:commentReference w:id="{id_}"/></w:r>'


def _range(id_: int, text: str) -> str:
    return (
        f'<w:commentRangeStart w:id="{id_}"/>{_run(text)}'
        f'<w:commentRangeEnd w:id="{id_}"/>{_reference(id_)}'
    )


def test_comment_at_a_point() -> None:
    """The comment on a range is still extracted."""
    body = f"<w:p>{_range(0, 'one')}</w:p><w:p>{_run('two')}{_reference(1)}</w:p>"
    comments = _comment(0, "on a word") + _comment(1, "at a point")
    with docx2python(_docx(body, comments)) as content:
        assert content.comments == [
            ("one", "Ann", _DATE, "on a word"),
            ("", "Ann", _DATE, "at a point"),
        ]


def test_comment_without_date() -> None:
    body = f"<w:p>{_range(0, 'one')}</w:p>"
    with docx2python(_docx(body, _comment(0, "no date", ""))) as content:
        assert content.comments == [("one", "Ann", "", "no date")]


def test_range_end_without_start() -> None:
    """Extracting the text does not fail."""
    body = f'<w:p>{_run("one")}<w:commentRangeEnd w:id="0"/>{_reference(0)}</w:p>'
    with docx2python(_docx(body, _comment(0, "no start"))) as content:
        assert content.text == "one"
        assert content.comments == [("", "Ann", _DATE, "no start")]
