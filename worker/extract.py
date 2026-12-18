import re
from email import policy
from email.parser import BytesParser
from io import BytesIO
from threading import Lock
from zipfile import ZipFile

import pypdfium2 as pdfium
from openpyxl import load_workbook
from PIL import Image

from .runtime import LIMIT, ocr

pdf_lock = Lock()


def pdf_page(raw, index):
    # PDFium access must be serialized, including closing native resources.
    with pdf_lock, pdfium.PdfDocument(raw) as doc:
        if not 1 <= len(doc) <= 50:
            raise ValueError("Expected 1–50 pages")
        page = doc[index]
        text = page.get_textpage().get_text_bounded()
        if text.strip():
            return len(doc), text, None
        w, h = page.get_size()
        if min(w, h) <= 0 or max(w, h) > 20000:
            raise ValueError("Invalid page bounds")
        scale = min(3, (LIMIT / (w * h)) ** 0.5 * 0.99)
        bitmap = page.render(scale=scale)
        return len(doc), "", bitmap.to_pil().copy()


def extract(raw, ext):
    stream = BytesIO(raw)
    if ext == "pdf":
        index = 0
        while True:
            pages, text, image = pdf_page(raw, index)
            boxes = []
            if image is not None:
                text, boxes = ocr(image)
            index += 1
            yield f"page {index}", text, boxes
            if index == pages:
                break
    elif ext in {"png", "jpeg", "jpg"}:
        image = Image.open(stream, formats=["PNG" if ext == "png" else "JPEG"])
        yield "image", *ocr(image)
    elif ext == "xlsx":
        with ZipFile(stream) as archive:
            if sum(item.file_size for item in archive.infolist()) > 40_000_000 or any(
                "vba" in name.lower() for name in archive.namelist()
            ):
                raise ValueError("Unsupported workbook")
        book = load_workbook(stream, read_only=True, keep_links=False)
        for sheet in book:
            if (sheet.max_row or 0) * (sheet.max_column or 0) > 100000:
                raise ValueError("Worksheet too large")
            for row in sheet:
                for cell in row:
                    if cell.value is not None and cell.data_type != "f":
                        yield sheet.title + "!" + cell.coordinate, str(cell.value), []
    elif ext == "eml":
        mail = BytesParser(policy=policy.default).parsebytes(raw)
        if not mail.keys():
            raise ValueError("Invalid email")
        part = mail.get_body(preferencelist=("plain",))
        yield "plain body", part.get_content() if part else "", []
    else:
        raise ValueError("Unsupported format")


patterns = {
    "quantity": r"\b(\d{1,3}(?:,\d{3})+|\d+)\s*(?:pcs|pieces|units|balls)\b",
    "currency": r"\b(USD|PKR|AED)\b",
    "date": r"\b(\d{1,4}[-/]\d{1,2}[-/]\d{1,4})\b",
    "term": r"\b(FOB|CIF|FCA|DDP)\b",
    "mode": r"\b(air|sea)\b",
    "target": r"(?:USD|PKR|AED)\s*(\d+(?:\.\d+)?)",
    **{
        key: rf"^{key}\s*:\s*([^\n]+)"
        for key in (
            "buyer",
            "product",
            "specification",
            "unit",
            "destination",
            "payment",
        )
    },
}


def proposals(text):
    for field, pattern in patterns.items():
        for match in re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE):
            value = match[1].strip()
            yield {
                "field": field,
                "value": value,
                "offset": match.start(1),
                "ambiguous": field == "date"
                and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value),
            }
