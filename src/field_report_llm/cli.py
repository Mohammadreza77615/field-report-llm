"""Command-line interface for the extraction examples."""

import argparse
import json
import sys
from pathlib import Path

from .extraction import extract_tables_by_page, extract_text_by_page, extract_with_native_pdf, extract_with_vision, hybrid_extract, render_page_to_image


def main():
    parser = argparse.ArgumentParser(description="Extract PDF text and tables using a local parser or an LLM.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--method", choices=("traditional", "vision", "native", "hybrid"), default="traditional")
    parser.add_argument("--model", default="gpt-4o", help="Model used for API methods")
    parser.add_argument("--min-chars", type=int, default=100, help="Hybrid threshold")
    args = parser.parse_args()
    try:
        if args.method == "traditional":
            texts = extract_text_by_page(args.pdf)
            tables = extract_tables_by_page(args.pdf)
            result = [{"page": number, "text": text, "tables": table} for number, (text, table) in enumerate(zip(texts, tables), 1)]
        elif args.method == "native":
            result = {"method": "native", "text": extract_with_native_pdf(args.pdf, model=args.model)}
        elif args.method == "vision":
            texts = extract_text_by_page(args.pdf)
            result = [{"page": number, "method": "vision", "text": extract_with_vision(render_page_to_image(args.pdf, number), model=args.model)} for number in range(1, len(texts) + 1)]
        else:
            result = hybrid_extract(args.pdf, min_chars=args.min_chars, vision=lambda image: extract_with_vision(image, model=args.model))
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, ValueError, ImportError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
