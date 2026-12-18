"""Black-box staging checks. No imports of application modules or database access."""

import csv
import hashlib
import json
import ssl
import time
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path
from uuid import uuid4

import httpx
import pyotp
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader

PRIVATE = Path(__file__).resolve().parents[1] / ".staging"
SITE = "https://127.0.0.1:9443"


def login(member):
    c = httpx.Client(
        base_url=SITE + "/api/v1/",
        headers={"Origin": SITE},
        verify=ssl.create_default_context(cafile=str(PRIVATE / "localhost.pem")),
        trust_env=False,
        timeout=70,
    )
    assert c.get("ready").json() == {"live": False, "staging": True, "ready": True}
    assert c.get("orders").status_code == 401
    seed = json.loads((PRIVATE / "identities.json").read_text())[member]["otp"]
    password = (PRIVATE / (member + ".password")).read_text()
    if time.time() % 30 > 27:
        time.sleep(3)
    data = {"member": member, "password": password, "otp": pyotp.TOTP(seed).now()}
    r = c.post("login", json=data)
    if r.status_code == 401:
        time.sleep(31 - time.time() % 30)
        data["otp"] = pyotp.TOTP(seed).now()
        r = c.post("login", json=data)
    assert r.status_code == 200, member
    assert "HttpOnly" in r.headers["set-cookie"] and "Secure" in r.headers["set-cookie"]
    assert c.post("login", json=data).status_code == 401
    return c


def execute():
    assert __debug__, "Run without -O"
    sales, finance, manager, review, docs, procurement, other = [
        login(name)
        for name in (
            "sialkot-sara",
            "sialkot-farah",
            "sialkot-mina",
            "sialkot-hina",
            "sialkot-zain",
            "sialkot-noor",
            "other-farah",
        )
    ]
    tag = uuid4().hex[:8]
    run_id = str(uuid4())
    created = sales.post(
        "enquiries",
        headers={"Idempotency-Key": run_id},
        json={
            "buyer": "=Demo-" + tag,
            "source": "Training balls and kits",
            "note": "Synthetic acceptance",
            "version": 0,
        },
    )
    assert created.status_code == 200, created.status_code
    state = created.json()
    path = "orders/" + state["id"] + "/"
    assert other.get(path + "history").status_code == 404
    assert (
        sales.post(
            path + "revisions", json={}, headers={"Origin": "https://elsewhere.invalid"}
        ).status_code
        == 403
    )
    print("PASS HTTPS, replay-resistant login, origin and tenant boundary")

    def act(c, action, status=200, retry=False, **data):
        nonlocal state
        headers = {"Idempotency-Key": str(uuid4())}
        data.setdefault("version", state["version"])
        result = c.post(path + action, headers=headers, json=data)
        assert result.status_code == status, (
            action,
            status,
            result.status_code,
            result.text[:120],
        )
        if status == 200:
            state = result.json()
            if retry:
                assert c.post(path + action, headers=headers, json=data).json() == state
        return state

    pic = Image.new("RGB", (970, 160), "white")
    ImageDraw.Draw(pic).text(
        (40, 35),
        "TradeThread 1200 pieces",
        fill="black",
        font=ImageFont.load_default(size=56),
    )
    binary = BytesIO()
    pic.save(binary, "PNG")

    def upload():
        return sales.post(
            path + "files",
            files={"file": ("scan.png", binary.getvalue(), "image/png")},
            data={"version": state["version"]},
            headers={"Idempotency-Key": str(uuid4())},
        )

    scan = upload()
    assert scan.status_code == 200, (scan.status_code, scan.text[:100])
    state = scan.json()
    assert upload().status_code == 409
    assert state["sources"][-1]["boxes"] and state["proposals"][0]["value"] == "1200"
    act(
        sales,
        "decisions",
        proposal=state["proposals"][0]["id"],
        decision="correct",
        value="1000",
        reason="Buyer PO",
    )
    assert state["fields"]["quantity"]["value"] == 1000
    print("PASS scanner, OCR, duplicate detection and attributed correction")
    a, b = "BALL-" + tag, "KIT-" + tag
    source = state["sources"][0]["id"]
    for sku, qty, cost in [(a, 600, "1000"), (b, 400, "500")]:
        act(
            sales,
            "product",
            sku=sku,
            unit="piece",
            quantity=qty,
            description="Training equipment",
            source=source,
        )
        act(
            procurement,
            "supplier-checks",
            supplier="Test-" + sku,
            sku=sku,
            unit="piece",
            quantity=qty,
            cost=cost,
            minimum=1,
            lead=1,
            evidence="Test call",
            expires="2099-01-01",
            confirmed=True,
        )
        act(
            review,
            "classification",
            sku=sku,
            hs="001234",
            pct="00123456",
            destination_code="Demo",
            edition="S",
            source="Fictional p.1",
            material="fixture",
            function="training",
            construction="sample",
            use="test",
            decision="approve",
        )
    pricing = {
        "term": "FCA",
        "mode": "Sea",
        "place": "Karachi",
        "risk": "sample",
        "responsibility": "sample",
        "rate": "280",
        "rate_source": "synthetic",
        "margin": "20",
        "packaging": "40000",
        "transport": "0",
        "freight": "56000",
        "fees": "0",
        "insurance": "0",
        "zero_reason": "Sample",
        "expires": "2099-01-01",
        "rate_until": "2099-01-01",
        "recipient": "Demo",
    }
    act(finance, "scenarios", 422, **(pricing | {"term": "CIF", "mode": "Air"}))
    act(finance, "scenarios", 422, **(pricing | {"margin": "100"}))
    act(finance, "scenarios", **pricing)
    q = act(sales, "submit")["quote"]
    assert q["sale"] == "4000.00"
    po = {
        a: {"quantity": 600, "sale": "3000.00", "unit": "piece"},
        b: {"quantity": 400, "sale": "1000.00", "unit": "piece"},
    }
    for sku in po:
        assert q["lines"][sku]["sale"] == po[sku]["sale"]
    act(sales, "approve", 403, hash=q["hash"], decision="approve")
    act(manager, "approve", hash=q["hash"], decision="approve")
    act(sales, "issue", 409, version=1, recipient="Demo", reference="Outdated")
    act(sales, "issue", recipient="Demo", reference="Synthetic")
    contract = {
        "term": "FCA",
        "mode": "Sea",
        "place": "Karachi",
        "currency": "USD",
        "sale": "4000.00",
        "evidence": "PO",
    }
    act(sales, "accept", lines=po | {b: po[b] | {"quantity": 399}}, **contract)
    assert state["differences"] and "reserved" not in state
    act(sales, "accept", lines=po, **contract)
    assert sorted(state["reserved"].values()) == [400, 600]
    print(
        "PASS independent USD 3000 + USD 1000 oracle, approvals, PO differences and reservations"
    )
    for sku in (a, b):
        p = act(
            docs,
            "preview-rule",
            sku=sku,
            name="Training clearance",
            jurisdiction="Sample",
            event="Dispatch",
            effective="2020-01-01",
            until="2099-01-01",
            required_until="2098-01-01",
            locator="Mock p.3",
            question=sku,
            answer="Training only",
        )["preview"]
        assert p["orders"] == [state["id"]]
        act(review, "publish-rule", preview=p["id"])
        act(
            docs,
            "certificate",
            rule=p["id"],
            issuer="Sample",
            reference="C1",
            issued="2020-01-01",
            expires="2099-01-01",
            attachment=source,
        )
        act(review, "verify-certificate", rule=p["id"])
    assert len(state["checklist"]) == 2 and all(
        item["valid"] for item in state["checklist"]
    )
    assert (
        act(sales, "question", query="Unknown deadline?")["answer"]["owner"]
        == "Reviewer"
    )
    assert act(sales, "question", query=a)["answer"]["locator"] == "Mock p.3"
    for ref in ["A", "B"]:
        counts = {a: 300, b: 200}
        box = {
            "id": "Pack",
            "contents": counts,
            "dimensions": "demo",
            "net": "45",
            "gross": "50",
        }
        shipment = {
            "shipment": ref,
            "invoice_lines": counts,
            "cartons": [box],
            "carrier": "Demo",
            "booking": "Test",
            "cutoff": "2030-01-02",
            "departure": "2030-01-03",
            "arrival": "2030-01-04",
            "recipient": "Buyer",
        }
        act(docs, "shipments", 422, **(shipment | {"cartons": [box, box]}))
        if ref == "A":
            act(docs, "shipments", **(shipment | {"invoice_lines": {a: 299, b: 201}}))
            assert len(state["shipments"]["A"]["findings"]) == 2
            act(docs, "validate", 409, shipment=ref)
        act(docs, "shipments", **shipment)
        checked = act(docs, "validate", shipment=ref)["shipments"][ref]
        assert checked["total"] == "2000.00"
        for doc in checked["docs"]:
            pdf = docs.get("artifacts/" + doc["id"]).content
            assert hashlib.sha256(pdf).hexdigest() == doc["sha"]
            assert "SYNTHETIC DRAFT" in PdfReader(BytesIO(pdf)).pages[0].extract_text()
            assert other.get("artifacts/" + doc["id"]).status_code == 404
        act(manager, "release", shipment=ref, hash=checked["hash"])
        act(
            docs,
            "presentation",
            shipment=ref,
            recipient="Buyer",
            channel="Manual",
            presented="2030-01-04",
            acknowledgement="Yes",
            discrepancy="None",
            reference="Synthetic",
        )
        act(docs, "dispatch", shipment=ref, actual="2030-01-03", evidence="Demo")
        act(
            finance,
            "invoice",
            shipment=ref,
            due="2020-01-01",
            basis="Synthetic overdue",
        )
    assert state["stage"] == "Shipped" and state["balance"] == "4000.00"
    print(
        "PASS per-product evidence, mixed cartons, split shipments, eight PDF hashes and tenant denials"
    )
    rows = list(csv.reader(StringIO(finance.get("collections?export=true").text)))
    assert rows[-1][-1] == finance.get("collections").json()["total"]
    assert (
        sum(
            Decimal(row[4])
            for row in rows
            if row[0] == state["id"] and row[1].startswith("'=")
        )
        == 4000
    )
    for value, entries in [
        ("1500", [("A", "1500")]),
        ("2500", [("A", "500"), ("B", "2000")]),
    ]:
        payment = act(
            finance,
            "receipt",
            reference=str(uuid4()),
            currency="USD",
            amount=value,
            fee="0",
        )
        key = list(payment["payments"])[-1]
        for ref, amount in entries:
            act(
                finance,
                "allocate",
                shipment=ref,
                amount=amount,
                receipt=key,
                retry=True,
            )
    assert act(finance, "close", reconciliation="Synthetic")["stage"] == "Closed"
    act(
        finance,
        "reverse",
        allocation=list(state["allocations"])[-1],
        reason="Test reversal",
    )
    assert state["stage"] == "Shipped" and state["balance"] == "2000.00"
    act(finance, "allocate", shipment="B", amount="2000", receipt=key)
    act(finance, "close", reconciliation="Reconciled after correction")
    print("PASS CSV, partial collection, idempotency, reversal and closure", tag)
    for c in (sales, finance, manager, review, docs, procurement, other):
        assert c.post("logout", json={}).status_code == 200
        assert c.get("orders").status_code == 401
        c.close()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    execute()
