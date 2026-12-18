from uuid import uuid4

from fastapi.testclient import TestClient

from backend.src.database.db import engine, migrate, run
from backend.src.main import app

migrate()
migrate()
base = "/api/v1/"


def client(name):
    c = TestClient(app)
    assert (
        c.post(base + "login", json={"member": name, "password": "demo"}).status_code
        == 200
    )
    return c


def post(c, path, key=None, **body):
    return c.post(
        base + path, json=body, headers={"Idempotency-Key": key or str(uuid4())}
    )


def create(c):
    r = post(c, "enquiries", buyer="Demo", note="Offer", source="1000 balls", version=0)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_t01():
    sales = client("sialkot-sara")
    other = client("other-farah")
    oid = create(sales)
    with engine.begin() as db:
        run(
            db,
            "INSERT INTO invoices VALUES ('sialkot',:oid,:oid,'fixture','2026-12-18','{}')",
            oid=oid,
        )
    assert client("sialkot-farah").get(base + "invoices/" + oid).status_code == 200
    assert other.get(base + "invoices/" + oid).status_code == 404
    assert other.get(base + "orders/" + oid + "/history").status_code == 404
    assert post(sales, "approvals/" + oid + "/decision", version=1).status_code == 403
    assert len(sales.get(base + "orders/" + oid + "/history").json()) == 1
    for tenant in ("sialkot", "other"):
        assert any(
            a["resource"] == oid and a["outcome"] == "denied"
            for a in client(tenant + "-omar").get(base + "audit").json()
        )


def test_replay_and_conflict():
    sales = client("sialkot-sara")
    oid = create(sales)
    path = "orders/" + oid + "/revisions"
    key = str(uuid4())
    first = post(sales, path, key, note="Revised", version=1)
    assert first.status_code == 200
    assert post(sales, path, key, note="Revised", version=1).json() == first.json()
    assert post(sales, path, key, note="Different", version=1).status_code == 409
    assert post(client("sialkot-ali"), path, note="Late", version=1).status_code == 409
    with engine.connect() as db:
        assert (
            run(db, "SELECT count(*) FROM outbox WHERE order_id=:oid", oid=oid).scalar()
            == 2
        )


def test_disabled():
    c = client("other-ali")
    try:
        with engine.begin() as db:
            run(db, "UPDATE staff SET enabled=0 WHERE id='other-ali'")
        assert c.get(base + "orders").status_code == 401
    finally:
        with engine.begin() as db:
            run(db, "UPDATE staff SET enabled=1 WHERE id='other-ali'")
