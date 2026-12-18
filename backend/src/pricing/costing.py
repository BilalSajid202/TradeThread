from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from ..core.common import require


def money(value):
    return value.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)


def calculate(lines, b, today):
    require(
        b.get("rate") and Decimal(b["rate"]) > 0, "Enter a positive PKR exchange rate"
    )
    require(
        b.get("rate_source") and date.fromisoformat(b["rate_until"]) >= today,
        "Rate expired or missing source",
    )
    rate = Decimal(b["rate"])
    margin = Decimal(b["margin"]) / 100
    require(
        0 <= margin < 1, "Margin must be between 0 and 100 percent exclusive of 100"
    )
    charges = Decimal(0)
    for field in ("packaging", "transport", "freight", "insurance", "fees"):
        require(str(b.get(field, "")).strip(), field + " missing")
        value = Decimal(b[field])
        require(
            value > 0 or (value == 0 and b.get("zero_reason", "").strip()),
            field + " must be positive or explained",
        )
        charges += value
    require(
        all(q > 0 and Decimal(c) > 0 for q, c in lines),
        "Positive quantities and costs required",
    )
    costs = [Decimal(q) * Decimal(c) for q, c in lines]
    basis = sum(costs)
    require(basis > 0, "Allocation basis missing")
    total = basis + charges
    target = total / (1 - margin) / rate
    allocated = [money(target * c / basis) for c in costs]
    residual = money(target) - sum(allocated)
    allocated[costs.index(max(costs))] += residual
    sale = sum(allocated)
    require(sale > 0, "Rounded total is zero")
    return {
        "cost": str(total),
        "sale": str(sale),
        "lines": list(map(str, allocated)),
        "residual": str(residual),
        "achieved": str(1 - total / (sale * rate)),
    }
