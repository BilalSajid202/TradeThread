import json
from datetime import date
from decimal import Decimal

from ..auth.session import allowed
from ..core.common import now, require, uid
from ..database.db import run
from ..pricing.costing import money

actions = {"invoice", "receipt", "allocate", "reverse", "dispute", "close", "reminder"}


def amount(value):
    number = Decimal(str(value))
    require(
        number.is_finite() and number > 0 and money(number) == number,
        "Enter positive USD with at most two decimals",
    )
    return money(number)


def process(db, actor, oid, action, b, s):
    allowed(db, actor, "invoice")
    require(s.get("agreement"), "Confirm order first")
    invoices = s.setdefault("invoices", {})
    payments = s.setdefault("payments", {})
    ledger = s.setdefault("allocations", {})
    key = uid()
    at = now()
    if action == "receipt":
        total = amount(b["amount"])
        fee = Decimal(b["fee"])
        require(
            fee.is_finite()
            and fee >= 0
            and b["reference"].strip()
            and b["currency"] == "USD",
            "Verify bank reference, fees and currency",
        )
        run(
            db,
            "INSERT INTO bank_evidence VALUES (:tenant,:key,:oid,:id,:at,:ref,:amount,:fee)",
            **actor,
            key=key,
            oid=oid,
            at=at,
            ref=b["reference"].strip(),
            amount=str(total),
            fee=str(fee),
        )
        payments[key] = {"amount": str(total), "unused": str(total), "at": at}
    elif action == "invoice":
        ref = b["shipment"]
        item = s["shipments"][ref]
        require(
            item.get("release") and ref not in invoices,
            "One invoice per released shipment",
        )
        due = (
            date.fromisoformat(b["due"]).isoformat()
            if b.get("basis", "").strip()
            else None
        )
        invoices[ref] = {
            "id": key,
            "total": item["total"],
            "balance": item["total"],
            "due": due,
            "basis": b.get("basis"),
            "bundle": item["release"],
            "dispute": False,
        }
        run(
            db,
            "INSERT INTO invoices VALUES (:tenant,:key,:oid,:id,:at,:payload)",
            **actor,
            key=key,
            oid=oid,
            at=at,
            payload=json.dumps(invoices[ref]),
        )
    elif action == "allocate":
        receipt = payments[b["receipt"]]
        inv = invoices[b["shipment"]]
        value = amount(b["amount"])
        require(
            value <= min(Decimal(receipt["unused"]), Decimal(inv["balance"])),
            "Allocation exceeds available receipt or invoice balance",
        )
        receipt["unused"] = str(Decimal(receipt["unused"]) - value)
        inv["balance"] = str(Decimal(inv["balance"]) - value)
        ledger[key] = {
            "receipt": b["receipt"],
            "shipment": b["shipment"],
            "amount": str(value),
            "at": at,
        }
    elif action == "reverse":
        entry = ledger[b["allocation"]]
        require(
            not entry.get("reversed") and b["reason"].strip(),
            "Check reversal reason or previous reversal",
        )
        entry.update(reversed=at, reason=b["reason"])
        inv = invoices[entry["shipment"]]
        receipt = payments[entry["receipt"]]
        inv["balance"] = str(Decimal(inv["balance"]) + Decimal(entry["amount"]))
        receipt["unused"] = str(Decimal(receipt["unused"]) + Decimal(entry["amount"]))
    elif action == "dispute":
        require(b["reason"].strip(), "Reason required")
        invoices[b["shipment"]]["dispute"] = (
            b["reason"] if b["status"] == "open" else False
        )
    elif action == "reminder":
        inv = invoices[b["shipment"]]
        require(Decimal(inv["balance"]) > 0, "No outstanding balance")
        s["reminder"] = {
            "status": "Draft for review",
            "text": f"Please confirm payment of USD {inv['balance']} for invoice {inv['id']}.",
        }
    elif action == "close":
        require(
            s["stage"] == "Shipped"
            and not s.get("incidents")
            and not s.get("review")
            and b["reconciliation"].strip(),
            "Complete fulfilment and reconcile first",
        )
        require(
            set(invoices) == set(s["shipments"])
            and sum(Decimal(i["total"]) for i in invoices.values())
            == Decimal(s["agreement"]["sale"]),
            "Check all invoice totals",
        )
        presented = {
            p["release"]
            for p in s.get("presentations", [])
            if p["discrepancy"].lower() == "none"
        }
        for ref, inv in invoices.items():
            require(
                inv["bundle"] == s["shipments"][ref].get("release")
                and inv["bundle"] in presented
                and not inv["dispute"]
                and Decimal(inv["balance"]) == 0,
                "Resolve open invoice, presentation or dispute",
            )
        require(
            all(Decimal(p["unused"]) == 0 for p in payments.values()),
            "Unallocated funds remain",
        )
        s["stage"] = "Closed"
        s["closure"] = {"by": actor.id, "at": at, "reference": b["reconciliation"]}
    if action in {"reverse", "receipt", "dispute"} and s["stage"] == "Closed":
        s["stage"] = "Shipped"
        s.pop("closure", None)
    s["balance"] = str(
        sum((Decimal(i["balance"]) for i in invoices.values()), Decimal("0.00"))
    )
