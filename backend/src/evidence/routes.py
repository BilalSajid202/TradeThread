import base64

from fastapi import APIRouter, Form, Request, UploadFile

from ..auth.session import allowed, user
from ..core.common import require
from ..database.db import engine
from ..orders.commands import command

app = APIRouter(prefix="/api/v1")


@app.post("/orders/{oid}/files")
def upload(request: Request, oid: str, file: UploadFile, version: int = Form()):
    with engine.connect() as db:
        allowed(db, user(db, request), "edit")
    raw = file.file.read(20_000_001)
    require(0 < len(raw) <= 20_000_000, "File must be between 1 byte and 20 MB")
    return command(
        request,
        oid,
        "imports",
        {
            "version": version,
            "file": base64.b64encode(raw).decode(),
            "name": file.filename,
        },
    )
