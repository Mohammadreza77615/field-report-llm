from types import SimpleNamespace
from pathlib import Path

import pytest

from field_report_llm import extraction

SAMPLE = Path(__file__).parents[1] / "data" / "synthetic_report.pdf"


def test_synthetic_sample_offline():
    texts = extraction.extract_text_by_page(SAMPLE)
    tables = extraction.extract_tables_by_page(SAMPLE)
    assert len(texts) == len(tables) == 3
    assert "SYNTHETIC SAMPLE" in texts[0]
    assert len(tables[1]) == 1
    assert "Fictional inventory example" not in texts[2]

def test_traditional_extraction_and_tables(monkeypatch):
    class Document:
        pages = [
            SimpleNamespace(extract_text=lambda: "first", extract_tables=lambda: []),
            SimpleNamespace(extract_text=lambda: None, extract_tables=lambda: [[["value"]]]),
        ]

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(extraction.pdfplumber, "open", lambda _: Document())
    assert extraction.extract_text_by_page("unused.pdf") == ["first", ""]
    assert extraction.extract_tables_by_page("unused.pdf") == [[], [[["value"]]]]


def test_hybrid_only_uses_vision_for_short_pages(monkeypatch):
    monkeypatch.setattr(extraction, "extract_text_by_page", lambda _: ["A" * 101, "short", ""])
    monkeypatch.setattr(extraction, "render_page_to_image", lambda _, page_number: page_number)
    pages = extraction.hybrid_extract("unused.pdf", vision=lambda image: f"vision page {image}")
    assert [page["method"] for page in pages] == ["traditional", "vision", "vision"]
    assert pages[1]["text"] == "vision page 2"


def test_hybrid_rejects_negative_threshold():
    with pytest.raises(ValueError):
        extraction.hybrid_extract("unused.pdf", min_chars=-1)


def test_native_pdf_builds_request_without_network(tmp_path):
    sample = tmp_path / "sample.pdf"
    sample.write_bytes(b"example")
    calls = []
    client = SimpleNamespace(responses=SimpleNamespace(create=lambda **kwargs: calls.append(kwargs) or SimpleNamespace(output_text="ok")))
    assert extraction.extract_with_native_pdf(sample, client=client) == "ok"
    content = calls[0]["input"][0]["content"]
    assert content[0]["filename"] == sample.name
    assert content[0]["file_data"].startswith("data:application/pdf;base64,")
