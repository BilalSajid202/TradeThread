import csv
from io import StringIO

from test_shipments import bundle, pack, reviewed
from test_workspace import base, client, post, uuid4

from backend.src.operations.reports import safe
from backend.src.operations.tasks import assess


def invoiced():
    path, save = reviewed()
    bundle(save, pack | {"invoice": 1000, "packed": 1000})
    save("zain", "dispatch", shipment="A", actual="2030-01-03", evidence="D1")
    s = save("farah", "invoice", shipment="A", due="2020-01-01", basis="Test contract")
    return path, save, s


def test_t13():
    path, _save, s = invoiced()
    c = client("sialkot-farah")
    for value, expected in [("1500", "2500.00"), ("2500", "0.00")]:
        ref = str(uuid4())
        s = post(
            c,
            path + "receipt",
            version=s["version"],
            reference=ref,
            currency="USD",
            fee="0",
            amount=value,
        ).json()
        assert ref not in str(s)
        data = {
            "version": s["version"],
            "receipt": list(s["payments"])[-1],
            "shipment": "A",
            "amount": value,
        }
        key = str(uuid4())
        s = post(c, path + "allocate", key, **data).json()
        assert post(c, path + "allocate", key, **data).json() == s
        assert s["balance"] == expected
    s = post(c, path + "close", version=s["version"], reconciliation="Matched").json()
    assert s["stage"] == "Closed"
    s = post(
        c,
        path + "reverse",
        version=s["version"],
        allocation=list(s["allocations"])[-1],
        reason="Correction",
    ).json()
    assert s["balance"] == "2500.00" and s["stage"] == "Shipped" and s["risk"]["tasks"]


def test_t14():
    checks = [
        {"valid": i < 9, "current": True, "rule": {"name": "certificate"}}
        for i in range(10)
    ]
    risk = assess({"checklist": checks})
    assert (
        "90%" in risk["coverage"]
        and risk["blocked"]
        and risk["tasks"][0]["owner"] == "Documentation"
    )
    checks[-1]["valid"] = True
    assert not assess({"checklist": checks})["blocked"]


def test_t15():
    invoiced()
    c = client("sialkot-farah")
    report = c.get(base + "collections").json()
    rows = list(csv.reader(StringIO(c.get(base + "collections?export=true").text)))
    assert rows[-1][-1] == report["total"]
    assert safe("  =1+1").startswith("'")
    assert client("sialkot-sara").get(base + "collections").status_code == 403


def test_t16():
    path, save = reviewed()
    save("zain", "shipments", **pack)
    s = save("zain", "validate", shipment="A")
    edition = s["checklist"][0]["id"]
    s = save("hina", "withdraw-rule", rule=edition, reason="Superseded")
    assert s["checklist"][0]["rule"]["previous"] == edition
    assert (
        post(
            client("sialkot-mina"),
            path + "release",
            version=s["version"],
            shipment="A",
            hash=s["shipments"]["A"]["hash"],
        ).status_code
        == 409
    )
    save("sara", "revisions", note="Manual review continues")
