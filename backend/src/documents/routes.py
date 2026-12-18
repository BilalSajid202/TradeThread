import base64

from fastapi import APIRouter, Request, Response

from ..audit.service import audit
from ..auth.session import user
from ..core.common import require
from ..database.db import engine, run

app = APIRouter(prefix="/api/v1")


@app.get("/artifacts/{key}")
def download(request: Request, key: str):
    with engine.begin() as db:
        actor = user(db, request)
        record = run(
            db,
            "SELECT content FROM artifacts WHERE tenant=:tenant AND id=:key",
            **actor,
            key=key,
        ).first()
        require(record, "Unavailable", 404)
        audit(db, actor, "download", key, "read")
        return Response(
            base64.b64decode(record.content),
            media_type="application/pdf",
            headers={"Cache-Control": "no-store"},
        )
