from decimal import Decimal

from test_quotes import client, post, price, uuid4
from test_shipments import bundle, pack


def test_two_skus_split_supply_and_mixed_cartons():
    codes = ["BALL-" + uuid4().hex, "KIT-" + uuid4().hex]
    s = post(
        client("sialkot-sara"),
        "enquiries",
        buyer="Demo",
        source="Balls and kits",
        note="Split",
        version=0,
    ).json()

    def save(member, action, **b):
        nonlocal s
        r = post(
            client("sialkot-" + member),
            "orders/" + s["id"] + "/" + action,
            version=s["version"],
            **b,
        )
        assert r.status_code == 200, r.text
        s = r.json()
        return s

    for sku, qty in zip(codes, [600, 400], strict=True):
        save(
            "sara",
            "product",
            sku=sku,
            description="Test",
            unit="piece",
            quantity=qty,
            source=s["sources"][0]["id"],
        )
        save(
            "hina",
            "classification",
            sku=sku,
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
        for supplier in ("North", "South"):
            save(
                "noor",
                "supplier-checks",
                supplier=supplier,
                sku=sku,
                unit="piece",
                quantity=qty // 2,
                cost="800",
                minimum=1,
                lead=3,
                confirmed=True,
                expires="2099-01-01",
                evidence="S",
            )
    save("farah", "scenarios", **price)
    q = save("sara", "submit")["quote"]
    assert [l["sale"] for l in q["lines"].values()] == ["2400.00", "1600.00"]
    save("mina", "approve", hash=q["hash"], decision="approve")
    save("sara", "issue", recipient="Demo", reference="Issue")
    lines = {
        k: {p: v[p] for p in ("unit", "sale", "quantity")}
        for k, v in q["lines"].items()
    }
    po = {
        "currency": "USD",
        "mode": "Sea",
        "sale": "4000.00",
        "term": "FCA",
        "place": "Karachi",
        "evidence": "PO",
    }
    save(
        "sara",
        "accept",
        **po,
        lines=lines | {codes[1]: lines[codes[1]] | {"quantity": 399}},
    )
    assert s["differences"] and "reserved" not in s
    save("sara", "accept", **po, lines=lines)
    assert len(s["reserved"]) == 4 and sum(s["reserved"].values()) == 1000
    for sku in codes:
        p = save(
            "zain",
            "preview-rule",
            sku=sku,
            name="Test",
            jurisdiction="Demo",
            event="Dispatch",
            effective="2020-01-01",
            until="2099-01-01",
            required_until="2098-01-01",
            locator="Sample",
            question="Evidence?",
            answer="Sample",
        )["preview"]
        save("hina", "publish-rule", preview=p["id"])
        save(
            "zain",
            "certificate",
            rule=p["id"],
            issuer="Demo",
            reference="C1",
            issued="2020-01-01",
            expires="2099-01-01",
            attachment=s["sources"][0]["id"],
        )
        save("hina", "verify-certificate", rule=p["id"])
    for key in ("A", "B"):
        qty = {codes[0]: 300, codes[1]: 200}
        box = {
            "id": "Box1",
            "net": "10",
            "gross": "11",
            "dimensions": "sample",
            "contents": qty,
        }
        details = pack | {"shipment": key, "invoice_lines": qty, "cartons": [box]}
        if key == "A":
            save(
                "zain",
                "shipments",
                **(details | {"invoice_lines": {codes[0]: 299, codes[1]: 201}}),
            )
            assert len(s["shipments"][key]["findings"]) == 2
            for bad in ([box, box], [box | {"contents": {codes[0]: 601}}]):
                assert (
                    post(
                        client("sialkot-zain"),
                        "orders/" + s["id"] + "/shipments",
                        version=s["version"],
                        **(details | {"cartons": bad}),
                    ).status_code
                    == 422
                )
        bundle(save, details)
        save("zain", "dispatch", shipment=key, actual="2030-01-03", evidence="D")
        save("farah", "invoice", shipment=key, due="2030-02-01", basis="PO")
    assert s["stage"] == "Shipped" and not any(s["reserved"].values())
    assert Decimal(s["balance"]) == 4000
