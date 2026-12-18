from datetime import date
from decimal import Decimal

from ..core.common import require
from ..pricing.costing import money


def prepare(b, agreement, previous):
    invoice, packed, capacity = (int(b[k]) for k in ("invoice", "packed", "capacity"))
    require(
        min(invoice, packed, capacity) > 0 and packed <= 1000000,
        "Check carton quantities",
    )
    require(
        Decimal(b["gross"]) >= Decimal(b["net"]) >= 0,
        "Gross must cover nonnegative net weight",
    )
    require(
        max(invoice, packed) + previous <= agreement["quantity"],
        "Exceeds agreed quantity",
    )
    require(
        date.fromisoformat(b["departure"]) <= date.fromisoformat(b["arrival"]),
        "Check departure and arrival",
    )
    keys = (
        "carrier",
        "booking",
        "cutoff",
        "departure",
        "arrival",
        "dimensions",
        "gross",
        "net",
        "recipient",
    )
    require(all(b[k].strip() for k in keys), "Booking details incomplete")
    findings = []
    if packed != invoice:
        findings.append(
            {
                "owner": "Documentation",
                "invoice": invoice,
                "packing_list": packed,
                "difference": invoice - packed,
            }
        )
    count = (packed + capacity - 1) // capacity
    require(count <= 10000, "Too many cartons")
    cartons = {
        f"CT-{i + 1}": min(capacity, packed - i * capacity) for i in range(count)
    }
    require(sum(cartons.values()) == packed, "Carton mismatch")
    return dict(
        invoice=invoice,
        packed=packed,
        cartons=cartons,
        findings=findings,
        total=str(money(Decimal(agreement["sale"]) * invoice / agreement["quantity"])),
        **{k: b[k] for k in keys},
    )
