import json
from datetime import date

from ..auth.session import allowed
from ..core.common import digest, now, require, uid
from ..database.db import run
from ..documents.pdf import render
from ..procurement.stock import supply
from ..trade.classification import classification, terms
from .costing import calculate

permissions = {
    "classification": "classify",
    "scenarios": "price",
    "submit": "edit",
    "approve": "approve",
    "issue": "edit",
    "accept": "edit",
}


def invalidate(state, action):
    quote = state.get("quote")
    if quote and action in {
        "fields",
        "decisions",
        "sources",
        "imports",
        "supplier-checks",
        "classification",
        "contacts",
        "revisions",
        "scenarios",
    }:
        quote["stale"] = True
        state["review"] = {
            "reason": action,
            "owner": "Sales",
            "affected": [
                "supplier coverage",
                "costing",
                "terms",
                "packing",
                "invoice",
                "approval",
            ],
        }


def process(db, actor, oid, action, b, s):
    allowed(db, actor, permissions[action])
    today = date.fromisoformat(now()[:10])
    if action == "classification":
        s["classification"] = classification(b, actor)
        return
    if action == "scenarios":
        terms(b)
        require(
            s.get("classification", {}).get("reviewed"), "Classification unresolved"
        )
        require(
            s.get("checks") and "quantity" in s.get("fields", {}),
            "Review quantity and supplier first",
        )
        require(
            not any(
                p["status"] == "pending"
                and p["field"] in {"quantity", "term", "mode", "date"}
                for p in s.get("proposals", [])
            ),
            "Resolve pending commercial changes first",
        )
        check = s["checks"][-1]
        qty = s["fields"]["quantity"]["value"]
        require(qty >= int(check["minimum"]), "Below minimum order")
        cost = run(
            db,
            "SELECT unit_pkr FROM check_costs WHERE tenant=:tenant AND id=:key",
            **actor,
            key=check["id"],
        ).scalar()
        result = calculate([(qty, cost)], b, today)
        key = uid()
        run(
            db,
            "INSERT INTO calculations VALUES (:tenant,:key,:oid,:id,:at,:payload)",
            **actor,
            key=key,
            oid=oid,
            at=now(),
            payload=json.dumps({"inputs": b, "unit_pkr": cost, "result": result}),
        )
        require(
            date.fromisoformat(b["expires"]) >= today and b["recipient"].strip(),
            "Quote expiry and recipient required",
        )
        scenario = dict(
            id=key,
            quantity=qty,
            pool=check["pool"],
            supply_check=check["id"],
            sale=result["sale"],
            currency="USD",
            edition="2020",
            preparer=actor.id,
            revision=b["version"],
            **{
                k: b[k]
                for k in (
                    "term",
                    "mode",
                    "place",
                    "risk",
                    "responsibility",
                    "expires",
                    "rate_until",
                    "recipient",
                )
            },
        )
        s.setdefault("scenarios", []).append(scenario)
        s["candidate"] = key
        return
    if action == "submit":
        require(s.get("candidate"), "Calculate a fresh scenario")
        scenario = s["scenarios"][-1]
        require(scenario["id"] == s.pop("candidate"), "Outdated calculation")
        fields = dict(buyer=s["buyer"], **scenario)
        docs = [
            render(db, actor, oid, title, fields)
            for title in ("Quotation", "Pro forma invoice")
        ]
        s["quote"] = dict(
            **scenario,
            documents=docs,
            submittedBy=actor.id,
            status="Submitted",
            hash=digest(json.dumps([fields, docs], sort_keys=True)),
        )
        s.pop("review", None)
    q = s.get("quote")
    require(
        q and not q.get("stale"), "Review changed dependencies before proceeding", 409
    )
    require(
        min(q["expires"], q["rate_until"]) >= today.isoformat(), "Quote or rate expired"
    )
    latest = run(
        db,
        "SELECT id FROM check_costs WHERE tenant=:tenant AND pool=:pool ORDER BY created DESC LIMIT 1",
        **actor,
        pool=q["pool"],
    ).scalar()
    require(q["supply_check"] == latest, "Supplier check superseded", 409)
    pool = run(
        db,
        "SELECT available,confirmed,expires FROM pools WHERE tenant=:tenant AND id=:pool",
        **actor,
        pool=q["pool"],
    ).first()
    require(
        pool
        and pool.confirmed
        and pool.expires >= today.isoformat()
        and pool.available >= q["quantity"],
        "Recheck verified stock",
    )
    if action == "approve":
        require(
            q["status"] == "Submitted"
            and actor.id not in {q["submittedBy"], q["preparer"]},
            "Independent approval required",
            403,
        )
        require(b["hash"] == q["hash"], "Snapshot changed", 409)
        q.update(
            status="Approved" if b["decision"] == "approve" else "Rejected",
            reviewer=actor.id,
            reviewed=now(),
        )
    if action == "issue":
        require(
            q["status"] == "Approved"
            and q["recipient"] == b["recipient"]
            and b["reference"].strip(),
            "Check approved recipient and reference",
        )
        q.update(status="Issued", reference=b["reference"], issued=now())
        s["stage"] = "Quoted"
    if action == "accept":
        require(
            q["status"] == "Issued" and b["evidence"].strip(),
            "Issued quote and buyer evidence required",
        )
        po = {
            "quantity": int(b["quantity"]),
            "sale": b["sale"],
            "mode": b["mode"],
            "term": b["term"],
            "currency": b["currency"],
            "place": b["place"],
        }
        s["differences"] = {
            k: {"offer": q[k], "buyer": v} for k, v in po.items() if q[k] != v
        }
        if s["differences"]:
            s["review"] = {
                "reason": "PO differs from offer",
                "owner": "Sales",
                "affected": list(s["differences"]),
            }
            return
        require(not s.get("agreement"), "Existing commitment requires an amendment")
        supplier, sku, unit = json.loads(q["pool"])
        s["stage"] = "Confirmed"
        supply(
            db,
            actor,
            oid,
            "reservations",
            {
                "supplier": supplier,
                "sku": sku,
                "unit": unit,
                "quantity": q["quantity"],
                "kind": "reserve",
            },
            s,
            now(),
        )
        q.update(status="Accepted", evidence=b["evidence"], accepted=now())
        s["agreement"] = q.copy()
        s.pop("review", None)
