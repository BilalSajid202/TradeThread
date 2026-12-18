from fastapi import APIRouter, Request

from ..auth.session import user
from ..core.common import require
from ..database.db import engine
from ..orders.repository import workspace

app = APIRouter(prefix="/api/v1")


@app.get("/orders/{oid}/search")
def search(oid: str, q: str, request: Request):
    require(q.strip(), "Enter a phrase")
    with engine.connect() as db:
        state = workspace(db, user(db, request), oid)
        return [s for s in state["sources"] if q.casefold() in s["text"].casefold()]
