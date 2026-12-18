import base64
import hashlib
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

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
        if label in {"Products", "Packages"}:
            columns = list(next(iter(value.values())))
            rows = [[label, *[c.title() for c in columns]]]
            for code, record in value.items():
                row = [code, *[record[c] for c in columns]]
                rows.append(
                    [Paragraph(escape(str(cell)), styles["BodyText"]) for cell in row]
                )
            table = LongTable(
                rows,
                colWidths=[440 / len(rows[0])] * len(rows[0]),
                repeatRows=1,
                splitInRow=1,
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d6eee8")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                    ]
                )
            )
            content.extend([table, Spacer(1, 12)])
            continue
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
