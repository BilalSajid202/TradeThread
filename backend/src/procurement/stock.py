import json
from datetime import date
from decimal import Decimal
from uuid import uuid4

from ..core.common import require as check
from ..database.db import run


def supply(db, actor, oid, action, b, state, at):
    key = str(uuid4())
    params = dict(**actor, oid=oid, at=at, key=key)
    pool = json.dumps([b["supplier"].strip(), b["sku"].strip(), b["unit"].strip()])
    check(all(json.loads(pool)), "Supplier, SKU and unit required")
    qty = int(b["quantity"])
    check(qty > 0, "Positive stock quantity required")
    params.update(pool=pool, qty=qty)
    if action == "supplier-checks":
        expires = date.fromisoformat(b["expires"]).isoformat()
        check(
            Decimal(b["cost"]) > 0
            and int(b["minimum"]) >= 0
            and int(b["lead"]) >= 0
            and b["evidence"].strip(),
            "Complete the supplier check",
        )
        run(
            db,
            "INSERT INTO pools VALUES (:tenant,:pool,:qty,:expires,:confirmed,:id,:at,1) ON CONFLICT(tenant,id) DO UPDATE SET available=:qty+COALESCE((SELECT SUM(quantity) FROM stock_moves WHERE tenant=:tenant AND pool=:pool),0), expires=:expires, confirmed=:confirmed,version=pools.version+1",
            **params,
            expires=expires,
            confirmed=int(b["confirmed"] is True),
        )
        run(
            db,
            "INSERT INTO check_costs VALUES (:tenant,:key,:pool,:cost,:id,:at)",
            **params,
            cost=str(b["cost"]),
        )
        state.setdefault("checks", []).append(
            dict(
                pool=pool,
                id=key,
                verifiedBy=actor.id,
                at=at,
                **{
                    k: b[k]
                    for k in [
                        "expires",
                        "minimum",
                        "lead",
                        "evidence",
                        "quantity",
                        "confirmed",
                    ]
                },
            )
        )
    else:
        kind = b["kind"]
        check(kind in {"reserve", "release", "fulfil"}, "Invalid movement")
        reserved = state.setdefault("reserved", {}).get(pool, 0)
        if kind == "reserve":
            check(state.get("stage") == "Confirmed", "Confirm order before reserving")
            result = run(
                db,
                "UPDATE pools SET available=available-:qty,version=version+1 WHERE tenant=:tenant AND id=:pool AND available>=:qty AND confirmed=1 AND expires>=:today",
                **params,
                today=at[:10],
            )
            check(result.rowcount == 1, "Insufficient or expired verified supply")
            qty = -qty
        else:
            check(reserved >= qty, "Exceeds reservation")
            if kind == "release":
                run(
                    db,
                    "UPDATE pools SET available=available+:qty,version=version+1 WHERE tenant=:tenant AND id=:pool",
                    **params,
                )
        run(
            db,
            "INSERT INTO stock_moves VALUES (:tenant,:key,:pool,:oid,:kind,:signed,:id,:at)",
            **params,
            kind=kind,
            signed=qty,
        )
        state["reserved"][pool] = reserved - qty
    state["availability"] = run(
        db,
        "SELECT available FROM pools WHERE tenant=:tenant AND id=:pool",
        **params,
    ).scalar()
