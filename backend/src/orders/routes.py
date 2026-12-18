from fastapi import APIRouter, Request

from ..auth.session import user
from ..core.common import require
from ..database.db import engine, run
from .commands import command
from .repository import workspace

app = APIRouter(prefix="/api/v1")


@app.get("/orders")
def orders(request: Request):
    with engine.connect() as db:
        actor = user(db, request)
        return [
            workspace(db, actor, r.id)
            for r in run(
                db,
                "SELECT id FROM orders WHERE tenant=:t ORDER BY updated DESC",
                t=actor.tenant,
            )
        ]


@app.get("/orders/{oid}/history")
def history(oid: str, request: Request):
    with engine.connect() as db:
        actor = user(db, request)
        workspace(db, actor, oid)
        return [
            dict(r)
            for r in run(
                db,
                "SELECT version,creator,created,payload FROM revisions WHERE tenant=:t AND id=:oid ORDER BY version DESC",
                t=actor.tenant,
                oid=oid,
            ).mappings()
        ]


@app.post("/enquiries")
def create(request: Request, body: dict):
    return command(request, "", "enquiries", body)


def mutate(request: Request, oid: str, action: str, body: dict):
    require(action not in {"enquiries", "imports"}, "Unknown command", 404)
    return command(request, oid, action, body)


@app.post("/approvals/{oid}/decision")
def decision(request: Request, oid: str, body: dict):
    return command(request, oid, "approve", body)


app.post("/orders/{oid}/{action}")(mutate)
