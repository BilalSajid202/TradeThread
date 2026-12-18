import base64
import hashlib
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from ..core.common import now, uid
from ..database.db import run


def render(db, actor, oid, kind, fields):
    out = BytesIO()
    styles = getSampleStyleSheet()

    def mark(canvas, doc):
        canvas.drawString(
            60, 810, "TradeThread    /    SYNTHETIC DRAFT    /    NOT FOR EXTERNAL USE"
        )
        canvas.drawString(60, 32, f"{oid}    /    {doc.page}")

    content = [Paragraph(escape(kind), styles["Title"])]
    for label, value in fields.items():
        content.extend(
            [
                Paragraph(escape(str(label)), styles["Heading3"]),
                Paragraph(escape(str(value)), styles["BodyText"]),
                Spacer(1, 6),
            ]
        )
    SimpleDocTemplate(out).build(content, onFirstPage=mark, onLaterPages=mark)
    raw = out.getvalue()
    key = uid()
    sha = hashlib.sha256(raw).hexdigest()
    run(
        db,
        "INSERT INTO artifacts VALUES (:tenant,:key,:oid,:id,:at,:kind,:sha,:content)",
        **actor,
        key=key,
        oid=oid,
        at=now(),
        kind=kind,
        sha=sha,
        content=base64.b64encode(raw).decode(),
    )
    return {"id": key, "kind": kind, "sha": sha}
