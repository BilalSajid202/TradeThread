import json
from decimal import InvalidOperation

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from ..audit.service import audit
from ..auth.session import allowed, user
from ..core.common import digest, now, require, uid
from ..database.db import engine, run
from ..evidence.intake import attach, intake
from ..finance import settlement
from ..logistics import bundles
from ..pricing.quotes import invalidate, permissions, process
from ..procurement.stock import supply
from ..trade import rules
from .amendments import compare, withdraw
from .repository import workspace


def apply(db, actor, oid, action, body, state):
    if action == "withdraw-request":
        allowed(db, actor, "edit")
        return withdraw(db, actor, oid, body, state)
    clean = not state.get("review") and not state.get("quote", {}).get("stale")
    if state.get("amendment") and action not in {"clarifications", "question"}:
        state["amendment"]["canWithdraw"] = False
    if action in settlement.actions:
        return settlement.process(db, actor, oid, action, body, state)
    if action in bundles.permissions:
        return bundles.process(db, actor, oid, action, body, state)
    if action in rules.permissions:
        return rules.process(db, actor, oid, action, body, state)
    invalidate(state, action)
    if action not in {
        "submit",
        "scenarios",
        "approve",
        "issue",
        "accept",
        "clarifications",
    }:
        state.pop("candidate", None)
    if action in permissions:
        return process(db, actor, oid, action, body, state)
    if action in {
        "imports",
        "fields",
        "decisions",
        "clarifications",
        "contacts",
        "supplier-checks",
        "reservations",
    }:
        allowed(
            db,
            actor,
            "supply" if action in {"supplier-checks", "reservations"} else "edit",
        )
        if action == "reservations" and state.get("agreement", {}).get("lines"):
            require(
                False,
                "Product reservations follow buyer acceptance and actual dispatch",
            )
        if action in {"reservations", "supplier-checks"}:
            return supply(db, actor, oid, action, body, state, now())
        return intake(db, actor, oid, action, body, state, now())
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
        attach(state, state["sources"][-1])
        if action == "sources":
            compare(db, actor, state, source, clean)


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
    state.pop("checklist", None)
    state.pop("risk", None)
    require(
        body.get("version") == version, "Stale revision. Reload before saving.", 409
    )
    try:
        apply(db, actor, oid, action, body, state)
    except (KeyError, ValueError, TypeError, AttributeError, InvalidOperation) as exc:
        raise HTTPException(
            422, "Missing or invalid field. Check dates, amounts and evidence."
        ) from exc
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
    result = workspace(db, actor, oid)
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
