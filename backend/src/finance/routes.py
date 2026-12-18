import json

from fastapi import APIRouter, HTTPException, Request

from ..audit.service import audit
from ..auth.session import user
from ..database.db import engine, run

app = APIRouter(prefix="/api/v1")


@app.get("/invoices/{oid}")
def invoice(request: Request, oid: str):
    with engine.begin() as db:
        actor = user(db, request)
        row = run(
            db,
            "SELECT payload FROM invoices WHERE tenant=:tenant AND id=:oid AND EXISTS (SELECT 1 FROM grants_by_action WHERE action='invoice' AND role=:role)",
            **actor,
            oid=oid,
        ).first()
        audit(db, actor, "invoice", oid, "read" if row else "denied")
        if row:
            return json.loads(row.payload)
    raise HTTPException(404, "Record unavailable")
