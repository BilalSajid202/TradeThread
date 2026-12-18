import secrets
import time

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from ..audit.service import audit
from ..core import config
from ..core.common import digest, require
from ..database.db import engine, run
from .credentials import authenticate, binding

app = APIRouter(prefix="/api/v1")


class Login(BaseModel):
    member: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)
    otp: str = Field(default="", max_length=6, pattern="^[0-9]*$")


@app.post("/login")
def login(body: Login, response: Response, request: Request):
    clock = int(time.time())
    with engine.begin() as db:
        actor = (
            run(
                db,
                "SELECT id,role,tenant FROM staff WHERE id=:id AND enabled=1",
                id=body.member,
            )
            .mappings()
            .first()
        )
        ok = authenticate(db, actor, body.password, body.otp, clock)
        if actor:
            audit(db, actor, "login", actor.id, "authenticated" if ok else "denied")
        if ok:
            token = secrets.token_urlsafe()
            run(
                db,
                "DELETE FROM sessions WHERE expires<=:clock OR token=:old",
                clock=clock,
                old=digest(request.cookies.get(config.cookie, "")),
            )
            run(
                db,
                "INSERT INTO sessions(token,member,expires,binding) VALUES (:token,:member,:expires,:binding)",
                token=digest(token),
                member=body.member,
                expires=clock + 3600,
                binding=binding(actor),
            )
    require(ok, "Invalid login", 401)
    response.set_cookie(
        config.cookie,
        token,
        httponly=True,
        samesite="strict",
        secure=config.hosted,
        max_age=3600,
    )
    return {"id": actor.id, "role": actor.role}


@app.post("/logout")
def logout(request: Request, response: Response):
    with engine.begin() as db:
        run(
            db,
            "DELETE FROM sessions WHERE token=:token",
            token=digest(request.cookies.get(config.cookie, "")),
        )
    response.delete_cookie(
        config.cookie, httponly=True, secure=config.hosted, samesite="strict"
    )
    return {"signedOut": True}
