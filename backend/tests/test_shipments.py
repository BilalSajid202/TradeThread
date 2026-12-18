import hashlib

from test_rules import reviewed
from test_workspace import base, client, post

pack = {
    "shipment": "A",
    "invoice": 600,
    "packed": 600,
    "capacity": 20,
    "gross": "100",
    "net": "90",
    "carrier": "Demo",
    "booking": "B1",
    "cutoff": "2030-01-01",
    "departure": "2030-01-03",
    "arrival": "2030-01-05",
    "dimensions": "10 cm cube",
    "recipient": "Buyer",
}


def test_t10_t11():
    path, save = reviewed()
    s = save("zain", "shipments", **pack)
    assert len(s["shipments"]["A"]["cartons"]) == 30
    second = pack | {"shipment": "B", "packed": 400, "invoice": 400}
    s = save("zain", "shipments", **second)
    assert len(s["shipments"]["B"]["cartons"]) == 20
    for invalid in ({"packed": 401}, {"gross": "80"}):
        assert (
            post(
                client("sialkot-zain"),
                path + "shipments",
                version=s["version"],
                **(second | invalid),
            ).status_code
            == 422
        )
    s = save("zain", "shipments", **(pack | {"packed": 580}))
    assert s["shipments"]["A"]["findings"][0]["difference"] == 20
    assert (
        post(
            client("sialkot-zain"),
            path + "validate",
            shipment="A",
            version=s["version"],
        ).status_code
        == 409
    )


def bundle(save, details):
    save("zain", "shipments", **details)
    s = save("zain", "validate", shipment=details["shipment"])
    s = save(
        "mina",
        "release",
        shipment=details["shipment"],
        hash=s["shipments"][details["shipment"]]["hash"],
    )
    return save(
        "zain",
        "presentation",
        shipment=details["shipment"],
        recipient="Buyer",
        channel="Manual",
        presented="2030-01-05",
        acknowledgement="Yes",
        discrepancy="None",
        reference="Ref",
    )


def test_t12():
    _path, save = reviewed()
    s = bundle(save, pack)
    original = s["shipments"]["A"]["release"]
    s = bundle(save, pack | {"booking": "B2"})
    latest = s["shipments"]["A"]["release"]
    assert s["bundles"][latest]["previous"] == original
    doc = s["bundles"][original]["docs"][0]
    raw = client("sialkot-zain").get(base + "artifacts/" + doc["id"]).content
    assert hashlib.sha256(raw).hexdigest() == doc["sha"] and raw.startswith(b"%PDF")
