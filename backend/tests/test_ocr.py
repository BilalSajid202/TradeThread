from io import BytesIO

import pytest
from fastapi import HTTPException
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from worker import runtime
from worker.extract import extract
from worker.scan import scan


def image():
    pic = Image.new("RGB", (970, 160), "white")
    ImageDraw.Draw(pic).text(
        (40, 35),
        "TradeThread 1200 pieces",
        fill="black",
        font=ImageFont.load_default(size=56),
    )
    return pic


def test_offline_scan_and_digital_page(monkeypatch):
    monkeypatch.setattr(runtime, "mode", "offline")
    stream = BytesIO()
    doc = Canvas(stream)
    doc.drawString(75, 700, "Original 1000 pieces")
    doc.showPage()
    doc.drawImage(ImageReader(image()), 40, 500, width=485, height=80)
    doc.save()
    native, scan_page = list(extract(stream.getvalue(), "pdf"))
    assert native[0] == "page 1" and "1000" in native[1] and not native[2]
    assert scan_page[0] == "page 2" and "1200" in scan_page[1] and scan_page[2]


def test_recover_without_engine(monkeypatch):
    monkeypatch.setenv("NODE_BINARY", "absent-engine")
    assert runtime.ocr(image()) == ("", [])


def test_no_unscanned_fallback(monkeypatch):
    monkeypatch.delenv("UPLOAD_SCANNER", raising=False)
    with pytest.raises(HTTPException) as err:
        scan(b"sample")
    assert err.value.status_code == 503


def test_page_limit():
    stream = BytesIO()
    doc = Canvas(stream)
    for _ in range(51):
        doc.showPage()
    doc.save()
    with pytest.raises(ValueError):
        list(extract(stream.getvalue(), "pdf"))
