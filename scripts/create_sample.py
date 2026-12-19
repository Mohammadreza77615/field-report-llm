"""Create a synthetic PDF with digital text, a table, and a scanned-style page."""

from pathlib import Path

import reportlab
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle

DESTINATION = Path(__file__).resolve().parents[1] / "data" / "synthetic_report.pdf"
PAGE_WIDTH, PAGE_HEIGHT = letter
SAMPLE_NOTICE = "SYNTHETIC SAMPLE - NOT REAL DATA"


def create_sample():
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    document = canvas.Canvas(str(DESTINATION), pagesize=letter)
    document.setTitle("Synthetic field report - fictional data")
    document.setAuthor("Synthetic example")
    document.setFont("Helvetica-Bold", 14)
    document.drawString(54, PAGE_HEIGHT - 55, SAMPLE_NOTICE)
    document.setFont("Helvetica-Bold", 17)
    document.drawString(54, PAGE_HEIGHT - 100, "Fictional Field Operations Report")
    lines = [
        "This document is a fabricated example for testing PDF extraction workflows.",
        "All locations, numbers, and events are invented and do not describe actual operations.",
        "The next page contains a small fictional table. The final page contains image-only text.",
        "The image page demonstrates the limitations of extracting text from a PDF text layer.",
    ]
    document.setFont("Helvetica", 11)
    for line_number, line in enumerate(lines):
        document.drawString(54, PAGE_HEIGHT - 145 - line_number * 22, line)
    document.showPage()

    document.setFont("Helvetica-Bold", 14)
    document.drawString(54, PAGE_HEIGHT - 55, SAMPLE_NOTICE)
    document.setFont("Helvetica", 11)
    document.drawString(54, PAGE_HEIGHT - 90, "Fictional counts follow; all values are placeholders for testing only.")
    table = Table([
        ["Fictional area", "Period A", "Period B", "Change"],
        ["Area A", "120", "135", "+15"],
        ["Area B", "90", "100", "+10"],
        ["Area C", "80", "75", "-5"],
    ], colWidths=[150, 90, 90, 90], rowHeights=30)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.7, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    table.wrapOn(document, PAGE_WIDTH, PAGE_HEIGHT)
    table.drawOn(document, 54, PAGE_HEIGHT - 250)
    document.showPage()

    document.setFont("Helvetica-Bold", 14)
    document.drawString(54, PAGE_HEIGHT - 55, SAMPLE_NOTICE)
    image = Image.new("RGB", (1200, 550), "white")
    drawing = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"), 26)
    drawing.rectangle((10, 10, 1190, 540), outline="black", width=3)
    drawing.text((50, 65), "SYNTHETIC MEMO - NOT REAL DATA", fill="black", font=font)
    drawing.text((50, 150), "Fictional inventory example: expected 50, counted 48.", fill="black", font=font)
    drawing.text((50, 225), "These invented numbers are used only for testing.", fill="black", font=font)
    drawing.text((50, 300), "No real people or organizations are referenced.", fill="black", font=font)
    document.drawInlineImage(image, 54, PAGE_HEIGHT - 390, width=504, height=231)
    document.save()


if __name__ == "__main__":
    create_sample()
