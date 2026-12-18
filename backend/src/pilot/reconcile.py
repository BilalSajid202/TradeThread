"""Read-only shadow ledger comparison."""

import csv
import json
import sys
from decimal import Decimal


def index(rows):
    records = {}
    for row in rows:
        key = row["order_ref"].strip().casefold()
        if not key or key in records:
            raise ValueError("Blank or ambiguous order reference")
        identity = tuple(
            row[k].strip() for k in ("buyer_id", "sku", "currency", "unit", "source")
        )
        lines = int(row["lines"])
        total = Decimal(row["total"])
        balance = Decimal(row["balance"])
        if (
            not all(identity)
            or lines < 1
            or not (0 <= balance <= total and total.is_finite())
        ):
            raise ValueError("Invalid mapping or ledger amount")
        records[key] = (identity, lines, total, balance)
    if not records:
        raise ValueError("Empty cohort")
    return records


def compare(office, shadow):
    a = index(office)
    b = index(shadow)
    differences = [
        key for key in sorted(a.keys() | b.keys()) if a.get(key) != b.get(key)
    ]

    def stats(data):
        return {
            c: {
                field: str(sum(v[i] for v in data.values() if v[0][2] == c))
                for i, field in enumerate(("lines", "total", "balance"), 1)
            }
            for c in sorted({v[0][2] for v in data.values()})
        }

    return {
        "differences": differences,
        "office": stats(a),
        "shadow": stats(b),
        "launch": False,
    }


if __name__ == "__main__":
    with (
        open(sys.argv[1], encoding="utf-8-sig") as ledger,
        open(sys.argv[2], encoding="utf-8-sig") as export,
    ):
        report = compare(csv.DictReader(ledger), csv.DictReader(export))
    print(json.dumps(report, indent=2))
    sys.exit(int(bool(report["differences"])))
