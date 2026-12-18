"""Aggregate pseudonymous cohort observations without authorising release."""

import csv
import json
import sys
from datetime import date
from math import isfinite
from statistics import median

rates = {
    "first_pass": ("passed", "reviewed"),
    "escaped": ("corrected", "released"),
    "change_detection": ("detected", "seeded"),
    "traceability": ("traceable", "artifacts"),
    "collections": ("visible", "open_invoices"),
    "adoption": ("end_to_end", "eligible"),
}


def summary(rows):
    dates = [date.fromisoformat(r["date"]) for r in rows]
    days = (max(dates) - min(dates)).days + 1 if dates else 0
    result = {
        "orders": len(rows),
        "days": days,
        "extend": len(rows) < 30 or days < 28,
        "unusual": [r["case"] for r in rows if r.get("exception")],
    }
    for name in ("quote_minutes", "document_minutes"):
        values = [float(r[name]) for r in rows if r.get(name)]
        if any(not isfinite(v) or v < 0 for v in values):
            raise ValueError("Invalid active minutes")
        result[name] = {
            "median": median(values) if values else None,
            "missing": len(rows) - len(values),
            "count": len(values),
        }
    for name, (num, den) in rates.items():
        pairs = [(int(r[num]), int(r[den])) for r in rows if r.get(num) and r.get(den)]
        if any(n < 0 or n > d for n, d in pairs):
            raise ValueError("Invalid counts for " + name)
        n = sum(p[0] for p in pairs)
        d = sum(p[1] for p in pairs)
        result[name] = {
            "numerator": n,
            "denominator": d,
            "rate": n / d if d else None,
            "missing": len(rows) - len(pairs),
        }
    return result


def report(rows):
    groups = {}
    seen = set()
    for row in rows:
        key = (row["cohort"], row["case"].strip())
        if key[0] not in {"baseline", "pilot"} or not key[1] or key in seen:
            raise ValueError("Invalid cohort or duplicate order")
        seen.add(key)
        group = tuple(row[k].strip() for k in ("route", "complexity", "shipments"))
        if not all(group):
            raise ValueError("Missing comparison group")
        groups.setdefault(group, {"baseline": [], "pilot": []})[key[0]].append(row)
    results = []
    for group, cohorts in sorted(groups.items()):
        a, b = summary(cohorts["baseline"]), summary(cohorts["pilot"])
        reductions = {}
        for metric in ("quote_minutes", "document_minutes", "escaped"):
            field = "rate" if metric == "escaped" else "median"
            old, new = a[metric][field], b[metric][field]
            reductions[metric] = 1 - new / old if old and new is not None else None
        results.append(
            {
                "group": group,
                "baseline": a,
                "pilot": b,
                "reductions": reductions,
                "extend": a["extend"] or b["extend"],
            }
        )
    return {"comparisons": results, "launch": False}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig") as observations:
        print(json.dumps(report(csv.DictReader(observations)), indent=2))
