import json
import re
from decimal import Decimal

from ..core.common import now, require
from ..database.db import run
from ..procurement.stock import supply


def count(value):
    require(
        re.fullmatch(r"[1-9][0-9]{0,8}", str(value)), "Use a positive whole quantity"
    )
    return int(value)


def edit_line(s, b, actor, action):
    require(
        not s.get("agreement"),
        "Accepted lines are immutable. Record a new request for review.",
        409,
    )
    lines = s.setdefault("products", {})
    sku = b["sku"].strip()
    require(
        re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", sku),
        "Use a product code without spaces",
    )
    if action == "remove-product":
        require(sku in lines, "Unknown SKU")
        del lines[sku]
    else:
        require(
            all(k == sku or k.casefold() != sku.casefold() for k in lines),
            "Use the existing SKU spelling",
        )
        require(
            any(src["id"] == b["source"] for src in s["sources"]),
            "Link source evidence",
        )
        require(
            b["description"].strip() and b["unit"].strip(),
            "Enter a specification and unit",
        )
        lines[sku] = {
            "sku": sku,
            "quantity": count(b["quantity"]),
            "unit": b["unit"].strip(),
            "description": b["description"].strip(),
            "source": b["source"],
            "by": actor.id,
        }
    s.setdefault("classifications", {}).pop(sku, None)
    s["stage"] = "Reviewing"


def allocations(q):
    if "lines" not in q:
        return [q]
    return [part for line in q["lines"].values() for part in line["allocations"]]


def plan(db, actor, s, today):
    require(s["products"], "Add products")
    latest = {c["pool"]: c for c in s.get("checks", [])}
    lines = {}
    costs = []
    for sku, line in s["products"].items():
        decision = s["classifications"].get(sku, {})
        require(decision.get("reviewed"), f"Classification unresolved for {sku}")
        remaining = line["quantity"]
        parts = []
        total = Decimal(0)
        for pool, check in latest.items():
            _, product, unit = json.loads(pool)
            if sku != product or unit != line["unit"]:
                continue
            stock = run(
                db,
                """SELECT available,unit_pkr,check_costs.id FROM pools JOIN check_costs
              ON pools.tenant=check_costs.tenant AND pools.id=check_costs.pool
              WHERE pools.tenant=:tenant AND pools.id=:pool AND confirmed=1 AND expires>=:today
              ORDER BY check_costs.created DESC LIMIT 1""",
                **actor,
                pool=pool,
                today=today.isoformat(),
            ).first()
            if not stock or stock.id != check["id"]:
                continue
            take = min(remaining, stock.available)
            if take < max(1, int(check["minimum"])):
                continue
            total += take * Decimal(stock.unit_pkr)
            parts.append({"pool": pool, "quantity": take, "supply_check": stock.id})
            remaining -= take
            if not remaining:
                break
        require(not remaining, f"{sku} needs {remaining} more verified {line['unit']}")
        lines[sku] = dict(**line, classification=decision, allocations=parts)
        costs.append((1, str(total)))
    return lines, costs


def verify(db, actor, q, today):
    for part in sorted(allocations(q), key=lambda p: p["pool"]):
        params = dict(**actor, pool=part["pool"])
        lock = " FOR UPDATE" if db.dialect.name == "postgresql" else ""
        stock = run(
            db,
            "SELECT available,confirmed,expires FROM pools WHERE tenant=:tenant AND id=:pool"
            + lock,
            **params,
        ).first()
        latest = run(
            db,
            "SELECT id FROM check_costs WHERE tenant=:tenant AND pool=:pool ORDER BY created DESC LIMIT 1",
            **params,
        ).scalar()
        require(part["supply_check"] == latest, "Supplier check superseded", 409)
        require(
            stock
            and stock.confirmed
            and stock.expires >= today.isoformat()
            and stock.available >= part["quantity"],
            "Recheck verified stock",
        )


def move(db, actor, oid, s, part, kind, quantity):
    supplier, sku, unit = json.loads(part["pool"])
    supply(
        db,
        actor,
        oid,
        "reservations",
        {
            "supplier": supplier,
            "sku": sku,
            "unit": unit,
            "kind": kind,
            "quantity": quantity,
        },
        s,
        now(),
    )


def public_lines(q):
    return {
        sku: {k: line[k] for k in ("description", "quantity", "unit", "sale")}
        for sku, line in q.get("lines", {}).items()
    }
