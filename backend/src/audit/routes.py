from fastapi import APIRouter, Request

from ..auth.session import allowed, user
from ..database.db import engine, run

app = APIRouter(prefix="/api/v1")


@app.get("/audit")
def events(request: Request):
    with engine.connect() as db:
        actor = user(db, request)
        allowed(db, actor, "audit")
        return [
            dict(r)
            for r in run(
                db,
                "SELECT * FROM audit WHERE tenant=:t ORDER BY created DESC",
                t=actor.tenant,
            ).mappings()
        ]
