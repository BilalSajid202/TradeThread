from ..core.common import digest, now, require, uid
from ..database.db import run


def compare(db, actor, state, source, can_withdraw):
    q = state.get("agreement") or state.get("quote")
    if not q:
        return
    proposed = {
        p["field"]: p["value"] for p in state["proposals"] if p["source"] == source
    }
    if not {"quantity", "mode"}.intersection(proposed):
        return
    if "lines" in q:
        state["amendment"] = {
            "source": source,
            "products": {sku: line["quantity"] for sku, line in q["lines"].items()},
            "canWithdraw": can_withdraw,
        }
        return
    qty = int(str(proposed.get("quantity", q["quantity"])).replace(",", ""))
    mode = proposed.get("mode", q["mode"]).title()
    row = run(
        db,
        "SELECT available,confirmed,expires FROM pools WHERE tenant=:tenant AND id=:pool",
        **actor,
        pool=q["pool"],
    ).first()
    covered = None
    if row and row.confirmed and row.expires >= now()[:10]:
        covered = row.available + state.get("reserved", {}).get(q["pool"], 0)
    state["amendment"] = {
        "source": source,
        "original": q["quantity"],
        "requested": qty,
        "mode": mode,
        "originalMode": q["mode"],
        "shortage": max(0, qty - covered) if covered is not None else None,
        "termConflict": mode == "Air" and q["term"] in {"CIF", "FOB"},
        "canWithdraw": can_withdraw,
    }


def withdraw(db, actor, oid, b, state):
    case = state.get("amendment")
    require(
        case and case["canWithdraw"] and case["source"] == b["source"],
        "Resolve other changes before withdrawal",
        409,
    )
    text = b["evidence"].strip()
    require(
        text and all(s["hash"] != digest(text) for s in state["sources"]),
        "New withdrawal evidence required",
    )
    key = uid()
    at = now()
    run(
        db,
        "INSERT INTO evidence VALUES (:tenant,:key,:oid,:sha,'withdrawal',:text,:id,:at)",
        **actor,
        key=key,
        oid=oid,
        sha=digest(text),
        text=text,
        at=at,
    )
    state["sources"].append(
        {"id": key, "hash": digest(text), "text": text, "author": actor.id}
    )
    for p in state["proposals"]:
        if p["source"] == case["source"]:
            require(p["status"] == "pending", "This request has been reviewed", 409)
            p.update(status="withdrawn", by=actor.id, at=at, evidence=key)
    state.setdefault("withdrawals", []).append(
        {"request": case["source"], "evidence": key, "at": at, "by": actor.id}
    )
    state.pop("amendment")
    state.pop("review", None)
    state["quote"].pop("stale", None)
