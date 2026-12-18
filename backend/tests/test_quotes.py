from datetime import date

import pytest
from fastapi import HTTPException
from test_workspace import client, create, post, uuid4

from backend.src.pricing.costing import calculate
from backend.src.trade.classification import terms

price = {
    "packaging": "40000",
    "transport": "0",
    "insurance": "0",
    "fees": "0",
    "zero_reason": "Synthetic",
    "freight": "56000",
    "margin": "20",
    "rate": "280",
    "rate_source": "FX-1",
    "rate_until": "2099-01-01",
    "term": "FCA",
    "mode": "Sea",
    "place": "Karachi",
    "expires": "2099-01-01",
    "recipient": "Demo",
    "risk": "handoff",
    "responsibility": "seller through handoff",
}


def test_t05_t06():
    assert calculate([(1000, "800")], price, date.today())["sale"] == "4000.00"
    for changes in [{"rate": ""}, {"margin": "100"}]:
        with pytest.raises(HTTPException):
            calculate([(1000, "800")], price | changes, date.today())
    with pytest.raises(HTTPException):
        terms(price | {"term": "CIF", "mode": "Air"})


def scenario():
    c = client("sialkot-sara")
    oid = create(c)
    path = "orders/" + oid + "/"
    version = 1

    def save(staff_name, action, **data):
        nonlocal version
        result = post(
            client("sialkot-" + staff_name), path + action, version=version, **data
        )
        assert result.status_code == 200, result.text
        version += 1
        return result.json()

    proposal = c.get("/api/v1/" + path + "history").json()
    import json

    ref = json.loads(proposal[0]["payload"])["proposals"][0]
    save("sara", "decisions", proposal=ref["id"], decision="accept", reason="verified")
    save(
        "noor",
        "supplier-checks",
        supplier="Alpha",
        sku=str(uuid4()),
        unit="piece",
        quantity=1000,
        cost="800",
        minimum=1,
        lead=3,
        confirmed=True,
        expires="2099-01-01",
        evidence="S1",
    )
    assert (
        post(
            client("sialkot-farah"), path + "scenarios", version=version, **price
        ).status_code
        == 422
    )
    save(
        "hina",
        "classification",
        hs="001234",
        pct="00123456",
        destination_code="D",
        edition="fixture",
        source="sample",
        material="m",
        function="f",
        construction="c",
        use="u",
        decision="approve",
    )
    save("farah", "scenarios", **price)
    q = save("sara", "submit")["quote"]
    save("mina", "approve", hash=q["hash"], decision="approve")
    return path, save


def test_t07():
    path, save = scenario()
    change = save("sara", "sources", source="1200 pieces by air")
    assert change["quote"]["stale"] and change["review"]["affected"]
    for version in (7, 8):
        assert (
            post(
                client("sialkot-sara"),
                path + "issue",
                version=version,
                recipient="Demo",
                reference="Issue",
            ).status_code
            == 409
        )


def accepted():
    path, save = scenario()
    save("sara", "issue", recipient="Demo", reference="Issue")
    po = {
        "currency": "USD",
        "mode": "Sea",
        "sale": "4000.00",
        "term": "FCA",
        "place": "Karachi",
        "evidence": "PO",
    }
    assert (
        save("sara", "accept", quantity=1200, **po)["differences"]["quantity"]["offer"]
        == 1000
    )
    order = save("sara", "accept", quantity=1000, **po)
    assert order["availability"] == 0 and order["stage"] == "Confirmed"
    return path, save


def test_accept():
    accepted()


def test_withdraw_quantity_and_mode_request():
    _, save = scenario()
    s = save("sara", "sources", source="Please increase to 1,200 pieces by air")
    case = s["amendment"]
    assert case["requested"] == 1200 and case["shortage"] == 200
    assert case["mode"] == "Air" and s["quote"]["quantity"] == 1000
    before = s["quote"]["hash"]
    s = save(
        "sara",
        "withdraw-request",
        source=case["source"],
        evidence="Buyer confirms original terms",
    )
    assert s["quote"]["hash"] == before and not s["quote"].get("stale")
    assert "amendment" not in s and s["withdrawals"][0]["request"] == case["source"]
