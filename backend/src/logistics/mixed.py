from collections import Counter
from datetime import date
from decimal import Decimal

from ..core.common import require
from ..orders.products import count, move
from ..pricing.costing import money


def prepare_multi(b, q, previous):
    require(
        date.fromisoformat(b["departure"]) <= date.fromisoformat(b["arrival"]),
        "Check shipment dates",
    )
    meta = {
        k: b[k].strip()
        for k in ("carrier", "booking", "cutoff", "departure", "arrival", "recipient")
    }
    require(all(meta.values()), "Complete the booking")
    items = q["lines"]
    invoice = {sku: count(qty) for sku, qty in b["invoice_lines"].items()}
    cartons = {}
    packed = Counter()
    gross = net = Decimal(0)
    for box in b["cartons"]:
        key = box["id"].strip()
        require(key and key not in cartons, "Duplicate or blank carton ID")
        weights = [Decimal(box[k]) for k in ("net", "gross")]
        require(
            0 <= weights[0] <= weights[1]
            and weights[1].is_finite()
            and box["dimensions"].strip(),
            "Check carton dimensions and weights",
        )
        contents = {sku: count(qty) for sku, qty in box["contents"].items()}
        require(contents, "Empty carton")
        packed.update(contents)
        net += weights[0]
        gross += weights[1]
        cartons[key] = {
            "contents": contents,
            "net": str(weights[0]),
            "gross": str(weights[1]),
            "dimensions": box["dimensions"],
        }
    require(invoice and cartons, "Enter invoice and cartons")
    lines = {}
    findings = []
    total = Decimal(0)
    for sku in sorted(set(invoice) | set(packed)):
        require(sku in items, "Unknown SKU " + sku)
        line = items[sku]
        requested = line["quantity"]
        billed = invoice.get(sku, 0)
        prior = [p["lines"][sku] for p in previous if sku in p["lines"]]
        used = sum(max(l["invoice"], l["packed"]) for l in prior)
        require(
            used + max(billed, packed[sku]) <= requested,
            "Exceeds agreed quantity for " + sku,
        )
        remaining = Decimal(line["sale"]) - sum(Decimal(l["total"]) for l in prior)
        value = (
            remaining
            if used + billed == requested
            else money(Decimal(line["sale"]) * billed / requested)
        )
        require(0 <= value <= remaining, "Reconcile split rounding for " + sku)
        total += value
        lines[sku] = {
            "invoice": billed,
            "packed": packed[sku],
            "unit": line["unit"],
            "total": str(value),
        }
        if billed != packed[sku]:
            findings.append(
                {
                    "sku": sku,
                    "owner": "Documentation",
                    "invoice": billed,
                    "packing_list": packed[sku],
                    "difference": billed - packed[sku],
                }
            )
    return dict(
        **meta,
        lines=lines,
        cartons=cartons,
        net=str(net),
        gross=str(gross),
        total=str(total),
        findings=findings,
    )


def check_reservations(s):
    for sku, line in s["agreement"]["lines"].items():
        available = sum(
            s["reserved"].get(part["pool"], 0) for part in line["allocations"]
        )
        planned = sum(
            item["lines"].get(sku, {}).get("packed", 0)
            for item in s["shipments"].values()
            if not item.get("dispatch")
        )
        require(planned <= available, "Reservation shortfall for " + sku)


def fulfil(db, actor, oid, s, key):
    item = s["shipments"][key]
    for sku, entry in item["lines"].items():
        remaining = entry["packed"]
        for part in s["agreement"]["lines"][sku]["allocations"]:
            take = min(remaining, s["reserved"].get(part["pool"], 0))
            if take:
                move(db, actor, oid, s, part, "fulfil", take)
                remaining -= take
        if remaining:
            s.setdefault("incidents", []).append(
                {"shipment": key, "reason": "Reservation shortfall for " + sku}
            )
    shipped = Counter()
    for ship in s["shipments"].values():
        if ship.get("dispatch"):
            shipped.update({sku: line["packed"] for sku, line in ship["lines"].items()})
    s["stage"] = (
        "Shipped"
        if all(
            shipped[k] == line["quantity"]
            for k, line in s["agreement"]["lines"].items()
        )
        else "Part shipped"
    )
