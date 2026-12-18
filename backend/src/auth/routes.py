import os
import secrets
import time

from fastapi import APIRouter, Request, Response

from ..core.common import digest, require
from ..database.db import engine, run, stage

app = APIRouter(prefix="/api/v1")


@app.post("/login")
def login(body: dict, response: Response):
    member = body.get("member", "")
    password = os.environ.get(
        "DEMO_" + member.upper().replace("-", "_"), "" if stage == "staging" else "demo"
    )
    with engine.begin() as db:
        actor = (
            run(db, "SELECT id,role FROM staff WHERE id=:id AND enabled=1", id=member)
            .mappings()
            .first()
        )
        require(
            actor
            and password
            and secrets.compare_digest(
                password.encode(), body.get("password", "").encode()
            ),
            "Invalid login",
            401,
        )
        token = secrets.token_urlsafe()
        run(
            db,
            "INSERT INTO sessions VALUES (:token,:member,:expires)",
            token=digest(token),
            member=member,
            expires=int(time.time()) + 3600,
        )
        response.set_cookie(
            "tt",
            token,
            httponly=True,
            samesite="strict",
            secure=stage == "staging",
            max_age=3600,
        )
        return dict(actor)


@app.post("/logout")
def logout(request: Request, response: Response):
    with engine.begin() as db:
        run(
            db,
            "DELETE FROM sessions WHERE token=:token",
            token=digest(request.cookies.get("tt", "")),
        )
    response.delete_cookie("tt")
    return {"signedOut": True}
