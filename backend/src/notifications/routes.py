import asyncio

from fastapi import (
    APIRouter,
    HTTPException,
    Request,
)
from fastapi.responses import StreamingResponse

from ..auth.session import user
from ..database.db import engine, run

app = APIRouter(prefix="/api/v1")


@app.get("/events")
def stream(request: Request):
    def snapshot():
        with engine.connect() as db:
            actor = user(db, request)
            return run(
                db, "SELECT count(*) FROM outbox WHERE tenant=:t", t=actor.tenant
            ).scalar()

    initial = snapshot()

    async def updates():
        last = None
        count = initial
        while True:
            if count != last:
                yield f"data: {count}\n\n"
                last = count
            await asyncio.sleep(1)
            try:
                count = await asyncio.to_thread(snapshot)
            except HTTPException:
                return

    return StreamingResponse(
        updates(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
