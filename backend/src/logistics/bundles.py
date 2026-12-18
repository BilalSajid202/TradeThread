import json

from ..auth.session import allowed
from ..core.common import digest, now, require, uid
from ..documents.pdf import render
from ..procurement.stock import supply
from ..trade.rules import checklist
from .mixed import check_reservations, fulfil, prepare_multi
from .packing import prepare

permissions = {
    "shipments": "prepare",
    "validate": "prepare",
    "release": "approve",
    "presentation": "prepare",
    "dispatch": "prepare",
}


def process(db, actor, oid, action, b, s):
    allowed(db, actor, permissions[action])
    q = s.get("agreement")
    require(q, "Confirm order first")
    shipments = s.setdefault("shipments", {})
    key = b["shipment"].strip()
    require(key, "Enter a shipment ID")
    item = shipments.get(key)
    previous = [ship for ref, ship in shipments.items() if ref != key]
    if action == "shipments":
        require(
            not item or not item.get("dispatch"),
            "Dispatched shipment requires incident review",
        )
        if "lines" in q:
            planned = prepare_multi(b, q, previous)
        else:
            planned = prepare(b, q, sum(ship["invoice"] for ship in previous))
        shipments[key] = dict(
            **planned,
            prepared=actor.id,
            status="Draft",
            correction=item.get("release") or item.get("correction") if item else None,
        )
        return
    require(item, "Shipment missing")
    if action == "presentation":
        require(item.get("release"), "Missing simulated release")
        fields = (
            "recipient",
            "channel",
            "presented",
            "acknowledgement",
            "discrepancy",
            "reference",
        )
        require(
            all(b[f].strip() for f in fields) and b["recipient"] == item["recipient"],
            "Verify presentation details",
        )
        s.setdefault("presentations", []).append(
            dict(release=item["release"], by=actor.id, **{f: b[f] for f in fields})
        )
        return
    if action == "dispatch":
        require(
            not item.get("dispatch") and b["evidence"].strip(),
            "Record distinct dispatch evidence",
        )
        item["dispatch"] = {
            "evidence": b["evidence"],
            "actual": b["actual"],
            "by": actor.id,
        }
        if not item.get("release") or item["findings"]:
            s.setdefault("incidents", []).append(
                {"shipment": key, "reason": "Dispatch without checked pack"}
            )
        if "lines" in q:
            return fulfil(db, actor, oid, s, key)
        supplier, sku, unit = json.loads(q["pool"])
        if s["reserved"].get(q["pool"], 0) >= item["packed"]:
            supply(
                db,
                actor,
                oid,
                "reservations",
                {
                    "kind": "fulfil",
                    "supplier": supplier,
                    "sku": sku,
                    "unit": unit,
                    "quantity": item["packed"],
                },
                s,
                now(),
            )
        else:
            s.setdefault("incidents", []).append(
                {"shipment": key, "reason": "Reservation shortfall"}
            )
        total = sum(i["packed"] for i in shipments.values() if i.get("dispatch"))
        s["stage"] = "Shipped" if total == q["quantity"] else "Part shipped"
        return
    require(
        not any(p["status"] == "pending" for p in s.get("proposals", [])),
        "Review pending proposals",
        409,
    )
    rules = checklist(db, actor, s, item["departure"])
    require(
        rules and all(i["valid"] for i in rules), "Review route and certificates", 409
    )
    require(
        not item["findings"] and not s.get("review") and not s.get("incidents"),
        "Resolve discrepancies first",
        409,
    )
    require(
        not item.get("release") and not item.get("dispatch"), "Use a correction", 409
    )
    if "lines" in q:
        check_reservations(s)
    else:
        require(
            s["reserved"].get(q["pool"], 0)
            >= sum(i["packed"] for i in shipments.values() if not i.get("dispatch")),
            "Reservation shortfall",
        )
    dependency = digest(
        json.dumps(
            [q, rules, item["booking"], item["recipient"], item["cartons"]],
            sort_keys=True,
        )
    )
    if action == "validate":
        common = {
            "order": oid,
            "shipment": key,
            "buyer": s["buyer"],
            "recipient": item["recipient"],
            "booking": item["booking"],
            **(
                {"Products": item["lines"]}
                if "lines" in q
                else {"quantity": item["invoice"]}
            ),
            "term": q["term"],
            "place": q["place"],
        }
        docs = [
            render(db, actor, oid, title, dict(**common, **details))
            for title, details in [
                (
                    "Commercial invoice",
                    {"total": item["total"], "currency": q["currency"]},
                ),
                (
                    "Packing list",
                    {
                        "cartons": len(item["cartons"]),
                        **({"Packages": item["cartons"]} if "lines" in q else {}),
                        "net": item["net"],
                        "gross": item["gross"],
                        "dimensions": item.get("dimensions", "See individual cartons"),
                    },
                ),
                (
                    "Booking instruction",
                    {
                        "carrier": item["carrier"],
                        "departure": item["departure"],
                        "mode": q["mode"],
                    },
                ),
                ("Presentation cover sheet", {"quote": q["id"], "reference": key}),
            ]
        ]
        item.update(
            status="Checked",
            docs=docs,
            dependency=dependency,
            checker=actor.id,
            hash=digest(json.dumps([docs, dependency], sort_keys=True)),
        )
    else:
        require(
            item.get("status") == "Checked"
            and item["dependency"] == dependency
            and item["hash"] == b["hash"],
            "Recheck changed pack",
            409,
        )
        require(
            actor.id not in {item["prepared"], item["checker"]},
            "Independent review required",
            403,
        )
        release = uid()
        s.setdefault("bundles", {})[release] = {
            "previous": item.get("correction"),
            "shipment": key,
            "by": actor.id,
            "at": now(),
            "hash": item["hash"],
            "docs": item["docs"],
            "recipient": item["recipient"],
            "revision": b["version"],
        }
        item.update(release=release, status="Simulated release")
