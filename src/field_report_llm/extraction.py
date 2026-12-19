"""Traditional, vision, native PDF, and hybrid extraction methods."""

import base64
import io
import os
from pathlib import Path
from typing import Callable

import pdfplumber

DEFAULT_VISION_MODEL = "gpt-4o"
VISION_PROMPT = (
    "Transcribe all visible content from this document page accurately, "
    "including any scanned or rotated text. Format tables as clean Markdown "
    "tables and clearly note table headers, numbers, and footnotes. "
    "Do not invent missing information."
)
PDF_PROMPT = (
    "Extract the full content of this PDF page by page. Label each section "
    "clearly as '## Page 1', '## Page 2', etc. Preserve tables as Markdown "
    "tables and transcribe all scanned text accurately."
)


def extract_text_by_page(pdf_path: str | Path) -> list[str]:
    with pdfplumber.open(pdf_path) as pdf:
        return [page.extract_text() or "" for page in pdf.pages]


def extract_tables_by_page(pdf_path: str | Path) -> list[list]:
    with pdfplumber.open(pdf_path) as pdf:
        return [page.extract_tables() or [] for page in pdf.pages]


def render_page_to_image(pdf_path: str | Path, page_number: int, dpi: int = 150):
    if page_number < 1 or dpi < 1:
        raise ValueError("Page number and DPI must be positive.")
    from pdf2image import convert_from_path

    images = convert_from_path(str(pdf_path), dpi=dpi, first_page=page_number, last_page=page_number)
    if not images:
        raise ValueError(f"Could not render page {page_number} from {pdf_path}.")
    return images[0]


def image_to_base64(image, fmt: str = "PNG") -> str:
    buffer = io.BytesIO()
    image.save(buffer, format=fmt)
    return base64.standard_b64encode(buffer.getvalue()).decode("ascii")


def create_client():
    from openai import OpenAI

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("Set OPENAI_API_KEY before using an API extraction method.")
    return OpenAI(api_key=api_key, base_url=os.environ.get("OPENAI_BASE_URL") or None)


def call_llm(prompt: str, system: str | None = None, model: str = "gpt-4o-mini", max_output_tokens: int = 1024, return_raw: bool = False, client=None):
    client = client or create_client()
    options = {"model": model, "input": prompt, "max_output_tokens": max_output_tokens}
    if system is not None:
        options["instructions"] = system
    response = client.responses.create(**options)
    return response if return_raw else response.output_text


def extract_with_vision(image, model: str = DEFAULT_VISION_MODEL, client=None) -> str:
    client = client or create_client()
    encoded_image = image_to_base64(image)
    response = client.responses.create(model=model, input=[{"role": "user", "content": [
        {"type": "input_image", "image_url": f"data:image/png;base64,{encoded_image}"},
        {"type": "input_text", "text": VISION_PROMPT},
    ]}])
    return response.output_text


def extract_with_native_pdf(pdf_path: str | Path, model: str = DEFAULT_VISION_MODEL, prompt: str | None = None, client=None) -> str:
    client = client or create_client()
    path = Path(pdf_path)
    encoded_pdf = base64.standard_b64encode(path.read_bytes()).decode("ascii")
    response = client.responses.create(model=model, input=[{"role": "user", "content": [
        {"type": "input_file", "filename": path.name, "file_data": f"data:application/pdf;base64,{encoded_pdf}"},
        {"type": "input_text", "text": prompt or PDF_PROMPT},
    ]}])
    return response.output_text


def hybrid_extract(pdf_path: str | Path, min_chars: int = 100, vision: Callable | None = None) -> list[dict]:
    if min_chars < 0:
        raise ValueError("min_chars must not be negative.")
    vision = vision or extract_with_vision
    results = []
    for page_number, text in enumerate(extract_text_by_page(pdf_path), start=1):
        if text and len(text.strip()) >= min_chars:
            results.append({"page": page_number, "method": "traditional", "text": text})
        else:
            image = render_page_to_image(pdf_path, page_number)
            results.append({"page": page_number, "method": "vision", "text": vision(image)})
    return results
