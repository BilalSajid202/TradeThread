import re
from email import policy
from email.parser import BytesParser
from io import BytesIO
from zipfile import ZipFile

import pytesseract
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader


def ocr(image):
    if image.width * image.height > 25_000_000:
        raise ValueError("Image too large")
    try:
        data = pytesseract.image_to_data(
            image, output_type=pytesseract.Output.DICT, timeout=25
        )
    except (OSError, RuntimeError):
        return "", []
    boxes = [
        (word, data["left"][i], data["top"][i], data["width"][i], data["height"][i])
        for i, word in enumerate(data["text"])
        if word.strip()
    ]
    return " ".join(b[0] for b in boxes), boxes


def extract(raw, ext):
    stream = BytesIO(raw)
    if ext == "pdf":
        doc = PdfReader(stream)
        if len(doc.pages) > 50:
            raise ValueError("PDF exceeds 50 pages")
        for n, page in enumerate(doc.pages, 1):
            text = page.extract_text()
            boxes = []
            if not text.strip() and page.images:
                text, boxes = ocr(page.images[0].image)
            yield f"page {n}", text, boxes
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
