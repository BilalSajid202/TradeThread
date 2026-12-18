import csv
import json
from decimal import Decimal
from io import StringIO

from fastapi import APIRouter, Request, Response

from ..audit.service import audit
from ..auth.session import allowed, user
from ..core.common import now
from ..database.db import engine, run

app = APIRouter(prefix="/api/v1")


def safe(value):
    return (
        "'" + value
        if value.lstrip().startswith(("=", "+", "-", "@"))
        or value.startswith(("\t", "\r", "\n"))
        else value
    )


@app.get("/collections")
def report(request: Request, overdue: bool = True, export: bool = False):
    with engine.begin() as db:
        actor = user(db, request)
        allowed(db, actor, "invoice")
        stamp = now()
        rows = []
        for row in run(
            db,
            "SELECT o.id,r.payload FROM orders o JOIN revisions r ON o.tenant=r.tenant AND o.id=r.id AND o.version=r.version WHERE o.tenant=:tenant ORDER BY o.id",
            **actor,
        ):
            s = json.loads(row.payload)
            for key, i in s.get("invoices", {}).items():
                if Decimal(i["balance"]) > 0 and (
                    not overdue or (i["due"] and i["due"] < stamp[:10])
                ):
                    rows.append(
                        [row.id, s["buyer"], key, i["due"] or "Unknown", i["balance"]]
                    )
        total = str(sum((Decimal(r[-1]) for r in rows), Decimal("0.00")))
        audit(db, actor, "export" if export else "collections", str(overdue), "read")
        if not export:
            return {"asOf": stamp, "rows": rows, "total": total}
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["Order", "Buyer", "Shipment", "Due", "USD"])
        writer.writerows([[safe(v) for v in row] for row in rows])
        writer.writerow(["Total", stamp, "Overdue" if overdue else "Open", "", total])
        return Response(
            output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=collections.csv"},
        )
