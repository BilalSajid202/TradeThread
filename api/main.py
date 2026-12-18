import asyncio
import hashlib
import json
import os
import secrets
import time
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import IntegrityError

from .db import engine, run, stage

app = FastAPI(title="TradeThread • synthetic only")
base = "/api/v1"


def now():
    return datetime.now(UTC).isoformat()


def uid():
    return str(uuid4())


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def require(condition, message, status=422):
    if not condition:
        raise HTTPException(status, message)


def user(db, request):
    actor = (
        run(
            db,
            "SELECT id,role,tenant FROM staff JOIN sessions ON member=id WHERE token=:token AND expires>:clock AND enabled=1",
            token=digest(request.cookies.get("tt", "")),
            clock=int(time.time()),
        )
        .mappings()
        .first()
    )
    require(actor, "Sign in again", 401)
    return actor


@app.post(base + "/login")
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


@app.post(base + "/logout")
def logout(request: Request, response: Response):
    with engine.begin() as db:
        run(
            db,
            "DELETE FROM sessions WHERE token=:token",
            token=digest(request.cookies.get("tt", "")),
        )
    response.delete_cookie("tt")
    return {"signedOut": True}


def audit(db, actor, action, resource, outcome):
    run(
        db,
        "INSERT INTO audit VALUES (:tenant,:event,:id,:at,:action,:resource,:outcome)",
        **actor,
        event=uid(),
        at=now(),
        action=action,
        resource=resource,
        outcome=outcome,
    )


def allowed(db, actor, action):
    require(
        run(
            db,
            "SELECT 1 FROM grants_by_action WHERE role=:role AND action=:action",
            role=actor.role,
            action=action,
        ).first(),
        "Permission denied",
        403,
    )


def workspace(db, actor, oid):
    row = run(
        db,
        "SELECT version,payload FROM revisions WHERE tenant=:tenant AND id=:oid ORDER BY version DESC LIMIT 1",
        tenant=actor.tenant,
        oid=oid,
    ).first()
    require(row, "Record unavailable", 404)
    return dict(id=oid, version=row.version, **json.loads(row.payload))


@app.get(base + "/orders")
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


@app.get(base + "/orders/{oid}/history")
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


@app.get(base + "/audit")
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


@app.get(base + "/events")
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


def apply(db, actor, oid, action, body, state):
    if action == "approve":
        allowed(db, actor, "approve")
        require(False, "No submitted approval", 409)
    allowed(db, actor, "edit")
    if action == "enquiries":
        buyer = body.get("buyer", "").strip()
        require(buyer, "Buyer required")
        party = uid()
        run(
            db,
            "INSERT INTO parties VALUES (:tenant,:party,:buyer,:id,:at)",
            **actor,
            party=party,
            buyer=buyer,
            at=now(),
        )
        run(
            db,
            "INSERT INTO orders VALUES (:tenant,:oid,:party,0,:id,:at,:at)",
            **actor,
            party=party,
            oid=oid,
            at=now(),
        )
        state.update(buyer=buyer, party=party, sources=[], stage="New")
    require(action in {"enquiries", "revisions", "sources"}, "Unknown command", 404)
    if action != "sources":
        note = body.get("note", "").strip()
        require(note, "Enter an enquiry note")
        state["note"] = note
    if action != "revisions":
        content = body.get("source", "")
        require(content.strip(), "Evidence required")
        source = uid()
        sha = digest(content)
        require(
            all(s["hash"] != sha for s in state["sources"]), "Duplicate source", 409
        )
        run(
            db,
            "INSERT INTO evidence VALUES (:tenant,:source,:oid,:sha,'message',:content,:id,:at)",
            **actor,
            source=source,
            oid=oid,
            sha=sha,
            content=content,
            at=now(),
        )
        state["sources"].append(
            {"id": source, "hash": sha, "text": content, "author": actor.id}
        )


def execute(db, actor, resource, action, body, key):
    require(key and len(key) <= 128, "Idempotency-Key required")
    signature = digest(json.dumps([resource, action, body], sort_keys=True))
    previous = run(
        db,
        "SELECT digest,result FROM retries WHERE tenant=:tenant AND member=:id AND key_id=:key",
        **actor,
        key=key,
    ).first()
    if previous:
        require(previous.digest == signature, "Key already used", 409)
        return json.loads(previous.result)
    oid = resource or uid()
    state = {} if not resource else workspace(db, actor, oid)
    version = state.pop("version", 0)
    state.pop("id", None)
    require(
        body.get("version") == version, "Stale revision. Reload before saving.", 409
    )
    apply(db, actor, oid, action, body, state)
    params = dict(**actor, oid=oid, v=version + 1, old=version, at=now())
    changed = run(
        db,
        "UPDATE orders SET version=:v,updated=:at WHERE tenant=:tenant AND id=:oid AND version=:old",
        **params,
    )
    require(changed.rowcount == 1, "Concurrent edit", 409)
    run(
        db,
        "INSERT INTO revisions VALUES (:tenant,:oid,:v,:payload,:id,:at)",
        **params,
        payload=json.dumps(state),
    )
    run(
        db,
        "INSERT INTO outbox VALUES (:tenant,:event,:oid,:v,:id,:at)",
        **params,
        event=uid(),
    )
    audit(db, actor, action, oid, "saved")
    result = dict(id=oid, version=version + 1, **state)
    run(
        db,
        "INSERT INTO retries VALUES (:tenant,:id,:key,:signature,:result)",
        **actor,
        key=key,
        signature=signature,
        result=json.dumps(result),
    )
    return result


def command(request, oid, action, body):
    with engine.connect() as db:
        actor = user(db, request)
    try:
        with engine.begin() as db:
            return execute(
                db,
                user(db, request),
                oid,
                action,
                body,
                request.headers.get("Idempotency-Key"),
            )
    except (HTTPException, IntegrityError) as exc:
        with engine.begin() as db:
            audit(db, actor, action, oid, "denied")
        if isinstance(exc, IntegrityError):
            raise HTTPException(
                409, "Concurrent edit. Retry with the same key."
            ) from exc
        raise


@app.post(base + "/enquiries")
def create(request: Request, body: dict):
    return command(request, "", "enquiries", body)


@app.post(base + "/orders/{oid}/{action}")
def mutate(request: Request, oid: str, action: str, body: dict):
    require(action != "enquiries", "Unknown command", 404)
    return command(request, oid, action, body)


@app.post(base + "/approvals/{oid}/decision")
def decision(request: Request, oid: str, body: dict):
    return command(request, oid, "approve", body)


@app.get(base + "/invoices/{oid}")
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
