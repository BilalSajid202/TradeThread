"""Bounded OCR of in-memory synthetic pages. No shell or network calls."""

import json
import os
import subprocess
from io import BytesIO
from pathlib import Path
from threading import BoundedSemaphore

import pytesseract
from PIL import Image, ImageOps

LIMIT = 16_000_000
slots = BoundedSemaphore(2)
script = Path(__file__).with_name("recognize.cjs")
mode = os.getenv("OCR_ENGINE", "offline")
if mode not in {"offline", "native", "manual"}:
    raise RuntimeError("Invalid OCR_ENGINE")
if os.getenv("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]


def ocr(image):
    if image.width * image.height > LIMIT:
        raise ValueError("Image too large")
    image = ImageOps.exif_transpose(image).convert("RGB")
    if mode == "manual":
        return "", []
    try:
        with slots:
            if mode == "offline":
                data = BytesIO()
                image.save(data, format="PNG")
                child = subprocess.run(
                    [os.getenv("NODE_BINARY", "node"), str(script)],
                    input=data.getvalue(),
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                return json.loads(child.stdout)
            data = pytesseract.image_to_data(
                image, output_type=pytesseract.Output.DICT, timeout=25
            )
            boxes = [
                (
                    word,
                    data["left"][i],
                    data["top"][i],
                    data["width"][i],
                    data["height"][i],
                )
                for i, word in enumerate(data["text"])
                if word.strip()
            ]
            return " ".join(b[0] for b in boxes), boxes
    except (OSError, RuntimeError, subprocess.SubprocessError, json.JSONDecodeError):
        return "", []


def probe():
    from PIL import ImageDraw, ImageFont

    image = Image.new("RGB", (970, 160), "white")
    ImageDraw.Draw(image).text(
        (40, 35),
        "TradeThread 1200 pieces",
        fill="black",
        font=ImageFont.load_default(size=56),
    )
    text, boxes = ocr(image)
    if "1200" not in text or not boxes:
        raise RuntimeError("OCR verification failed. Manual entry still available.")
    print(f"OCR verified • {mode} • {len(boxes)} word boxes")


if __name__ == "__main__":
    probe()
