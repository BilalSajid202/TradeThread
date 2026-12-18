import json
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

from PIL import Image
from test_workspace import base, client, create, engine, post, run, uuid4


def test_t02_t03():
    c = client("sialkot-sara")
    oid = create(c)
    path = "orders/" + oid + "/"
    scan = BytesIO()
    Image.new("RGB", (64, 64), "white").save(scan, "PNG")

    def upload(v):
        return c.post(
            base + path + "files",
            files={"file": ("test.png", scan.getvalue())},
            data={"version": v},
            headers={"Idempotency-Key": str(uuid4())},
        )

    assert upload(1).status_code == 200
    assert upload(2).status_code == 409
    r = post(c, path + "sources", source="1200 pieces by 01/02/27", version=2).json()
    old, new, day = r["proposals"]
    assert old["source"] != new["source"] and new["conflict"] and day["ambiguous"]
    assert "fields" not in r
    r = post(
        c,
        path + "decisions",
        proposal=new["id"],
        decision="correct",
        reason="Buyer corrected",
        value="1100",
        version=3,
    ).json()
    assert (
        r["fields"]["quantity"]["value"] == 1100
        and r["proposals"][1]["value"] == "1200"
    )
    assert (
        post(c, path + "clarifications", version=4).json()["clarification"]["status"]
        == "Awaiting approval"
    )


def test_t04():
    sales = client("sialkot-sara")
    proc = client("sialkot-noor")
    orders = [create(sales), create(sales)]
    # Precondition of the reservation test, pending the quote acceptance slice.
    with engine.begin() as db:
        for oid in orders:
            state = json.loads(
                run(db, "SELECT payload FROM revisions WHERE id=:oid", oid=oid).scalar()
            )
            state["stage"] = "Confirmed"
            run(
                db,
                "UPDATE revisions SET payload=:p WHERE id=:oid",
                p=json.dumps(state),
                oid=oid,
            )
    supply = {"supplier": "Test", "sku": str(uuid4()), "unit": "piece"}

    def snapshot(version, expires):
        return post(
            proc,
            "orders/" + orders[0] + "/supplier-checks",
            version=version,
            **supply,
            quantity=1000,
            cost="800",
            lead=2,
            minimum=1,
            confirmed=True,
            expires=expires,
            evidence="Call A",
        )

    assert snapshot(1, "2099-01-01").status_code == 200

    def reserve(i):
        return post(
            client("sialkot-noor"),
            "orders/" + orders[i] + "/reservations",
            version=2 - i,
            kind="reserve",
            quantity=[700, 500][i],
            **supply,
        )

    with ThreadPoolExecutor(2) as workers:
        results = list(workers.map(reserve, [0, 1]))
    assert sorted(r.status_code for r in results) == [200, 422]
    v = 3 if results[0].status_code == 200 else 2
    assert snapshot(v, "2001-01-01").status_code == 200
    assert (
        post(
            proc,
            "orders/" + orders[0] + "/reservations",
            version=v + 1,
            kind="reserve",
            quantity=1,
            **supply,
        ).status_code
        == 422
    )
