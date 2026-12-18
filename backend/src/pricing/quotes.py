import json
from datetime import date
from decimal import Decimal

from ..auth.session import allowed
from ..core.common import digest, now, require, uid
from ..database.db import run
from ..documents.pdf import render
from ..orders import products
from ..trade.classification import classification, terms
from .costing import calculate

permissions = {
    "classification": "classify",
    "product": "edit",
    "remove-product": "edit",
    "scenarios": "price",
    "submit": "edit",
    "approve": "approve",
    "issue": "edit",
    "accept": "edit",
}


def invalidate(state, action):
    quote = state.get("quote")
    if quote and action in {
        "product",
        "remove-product",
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
    if action in {"product", "remove-product"}:
        return products.edit_line(s, b, actor, action)
    if action == "classification":
        if "products" in s:
            require(b["sku"] in s["products"], "Select an order SKU")
            s["classifications"][b["sku"]] = classification(b, actor)
        else:
            s["classification"] = classification(b, actor)
        return
    if action == "scenarios":
        terms(b)
        require(not s.get("agreement"), "Use an amendment for an accepted order")
        require(
            not any(
                p["status"] == "pending"
                and p["field"] in {"quantity", "term", "mode", "date"}
                for p in s.get("proposals", [])
            ),
            "Resolve pending commercial changes first",
        )
        if "products" in s:
            lines, costs = products.plan(db, actor, s, today)
            result = calculate(costs, b, today)
            for line, total in zip(lines.values(), result["lines"], strict=True):
                require(Decimal(total) > 0, "Zero-value product after rounding")
                line["sale"] = total
            extra = {"lines": lines}
        else:
            require(
                s.get("classification", {}).get("reviewed"), "Classification unresolved"
            )
            require(
                s.get("checks") and "quantity" in s.get("fields", {}),
                "Review quantity and supplier first",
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
            costs = [(qty, cost)]
            result = calculate(costs, b, today)
            extra = {
                "quantity": qty,
                "pool": check["pool"],
                "supply_check": check["id"],
            }
        key = uid()
        run(
            db,
            "INSERT INTO calculations VALUES (:tenant,:key,:oid,:id,:at,:payload)",
            **actor,
            key=key,
            oid=oid,
            at=now(),
            payload=json.dumps({"inputs": b, "costs": costs, "result": result}),
        )
        require(
            date.fromisoformat(b["expires"]) >= today and b["recipient"].strip(),
            "Quote expiry and recipient required",
        )
        scenario = dict(
            id=key,
            **extra,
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
        fields = {
            k: scenario[k]
            for k in (
                "id",
                "recipient",
                "currency",
                "sale",
                "term",
                "edition",
                "mode",
                "place",
                "risk",
                "responsibility",
                "expires",
            )
        }
        fields.update(buyer=s["buyer"])
        if "lines" in scenario:
            fields["Products"] = products.public_lines(scenario)
        else:
            fields["quantity"] = scenario["quantity"]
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
    products.verify(db, actor, q, today)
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
            **({} if "lines" in q else {"quantity": products.count(b["quantity"])}),
            "sale": b["sale"],
            "mode": b["mode"],
            "term": b["term"],
            "currency": b["currency"],
            "place": b["place"],
        }
        s["differences"] = {
            k: {"offer": q[k], "buyer": v} for k, v in po.items() if q[k] != v
        }
        if "lines" in q:
            offered = {
                sku: {k: line[k] for k in ("quantity", "sale", "unit")}
                for sku, line in q["lines"].items()
            }
            received = {
                sku: {
                    "quantity": products.count(line["quantity"]),
                    "unit": line["unit"],
                    "sale": line["sale"],
                }
                for sku, line in b["lines"].items()
            }
            for sku in sorted(offered.keys() | received.keys()):
                if offered.get(sku) != received.get(sku):
                    s["differences"]["SKU " + sku] = {
                        "offer": offered.get(sku),
                        "buyer": received.get(sku),
                    }
        if s["differences"]:
            s["review"] = {
                "reason": "PO differs from offer",
                "owner": "Sales",
                "affected": list(s["differences"]),
            }
            return
        require(not s.get("agreement"), "Existing commitment requires an amendment")
        s["stage"] = "Confirmed"
        for part in products.allocations(q):
            products.move(db, actor, oid, s, part, "reserve", part["quantity"])
        q.update(status="Accepted", evidence=b["evidence"], accepted=now())
        s["agreement"] = q.copy()
        s.pop("review", None)
