import io

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, TextStringObject

from app.services import school_store, textbook


@pytest.fixture(autouse=True)
def local_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(school_store, "DATA_DIR", tmp_path)


def make_chapter(pages, password=None):
    """Build a small text PDF without any third-party fixture or network call."""
    writer = PdfWriter()
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    for text in pages:
        page = writer.add_blank_page(width=500, height=700)
        if text is None:
            continue
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
        })
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        content = DecodedStreamObject()
        content.set_data(f"BT /F1 12 Tf 1 0 0 1 15 650 Tm ({escaped}) Tj ET".encode("ascii"))
        page[NameObject("/Contents")] = writer._add_object(content)
    if password:
        writer.encrypt(password)
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


def test_real_page_citations_and_masked_query():
    source_text = "Green plants make food by photosynthesis using sunlight, water and carbon dioxide."
    document = make_chapter([None, "Triangle angles add to one hundred and eighty degrees.", source_text])
    assert textbook.current_chapter() is None
    first = textbook.upload_chapter(document, "School science")
    assert first == {"title": "School science", "revision": 1, "page_count": 3, "passage_count": 2}
    assert textbook.current_chapter() == first
    assert textbook.read_pdf(1) == document
    result = textbook.search_chapter("My account number is [ACCOUNT NUMBER REDACTED]. How do plants make food?")
    assert result == {"chapter": first, "passages": [{"page": 3, "text": source_text}]}
    assert textbook.search_chapter("Please explain how volcanoes erupt in this chapter")["passages"] == []
    assert textbook.search_chapter("My account number is [ACCOUNT NUMBER REDACTED].")["passages"] == []
    assert textbook.search_chapter("explain chapter page")["passages"] == []


def test_replacement_invalidates_old_page_and_search_snapshot():
    first = make_chapter(["Living plants use sunlight to make food."])
    second = make_chapter(["Water evaporates from lakes and condenses into clouds."])
    assert textbook.upload_chapter(first, "Life science")["revision"] == 1
    updated = textbook.upload_chapter(second, "Water")
    assert updated["revision"] == 2 and textbook.read_pdf(2) == second
    assert textbook.read_pdf(1) is None
    assert textbook.search_chapter("How do plants make food?") == {"chapter": updated, "passages": []}


def test_invalid_upload_preserves_active_chapter():
    document = make_chapter(["Rain falls from clouds during precipitation."])
    original = textbook.upload_chapter(document, "Weather")
    invalid = [
        b"arbitrary bytes", b"%PDF-1.4 truncated", make_chapter([None]),
        make_chapter(["A protected chapter cannot be read."], password="example"),
        make_chapter([None] * (textbook.MAX_PAGES + 1)),
        b"%PDF-" + bytes(textbook.MAX_BYTES),
    ]
    for candidate in invalid:
        with pytest.raises(textbook.TextbookError):
            textbook.upload_chapter(candidate, "Replacement")
    assert textbook.current_chapter() == original and textbook.read_pdf(1) == document


def test_attached_or_automatic_content_is_rejected():
    for active_feature in ("javascript", "attachment"):
        writer = PdfWriter(clone_from=io.BytesIO(make_chapter(["Plants make food in their leaves."])))
        if active_feature == "javascript":
            writer.root_object[NameObject("/OpenAction")] = DictionaryObject({
                NameObject("/S"): NameObject("/JavaScript"),
                NameObject("/JS"): TextStringObject("app.alert('demo');"),
            })
        else:
            writer.add_attachment("example.txt", b"Embedded sample")
        stream = io.BytesIO()
        writer.write(stream)
        with pytest.raises(textbook.TextbookError, match="automatic actions"):
            textbook.upload_chapter(stream.getvalue(), "Active document")
        assert textbook.current_chapter() is None
