import pyotp
import pytest
from fastapi.testclient import TestClient
from test_workspace import app, base, engine, run

from backend.src.auth.credentials import hasher
from backend.src.core import config


def test_hosted_auth(monkeypatch):
    member = "other-omar"
    with engine.begin() as db:
        run(db, "DELETE FROM login_guard WHERE member=:member", member=member)
    secret = pyotp.random_base32()
    site = "https://localhost:9443"
    password = "temporary-fixture-password"
    account = {
        "tenant": "other",
        "role": "Auditor",
        "otp": secret,
        "hash": hasher.hash(password),
    }
    for key, value in {
        "hosted": True,
        "stage": "staging",
        "cookie": "__Host-tt",
        "origin": site,
        "accounts": {member: account},
    }.items():
        monkeypatch.setattr(config, key, value)
    c = TestClient(app, base_url=site)
    data = {"member": member, "password": password}
    assert c.post(base + "login", json=data).status_code == 403
    c.headers["origin"] = site
    assert c.post(base + "login", json=data).status_code == 401
    assert c.post(base + "login", json=data | {"password": "demo"}).status_code == 401
    data["otp"] = pyotp.TOTP(secret).now()
    r = c.post(base + "login", json=data)
    assert r.status_code == 200
    assert "HttpOnly" in r.headers["set-cookie"] and "Secure" in r.headers["set-cookie"]
    assert c.post(base + "login", json=data).status_code == 401
    assert c.get(base + "orders").status_code == 200
    account["otp"] = pyotp.random_base32()
    assert c.get(base + "orders").status_code == 401
    for _ in range(5):
        assert (
            c.post(base + "login", json=data | {"password": "bad"}).status_code == 401
        )
    assert (
        c.post(
            base + "login", json=data | {"otp": pyotp.TOTP(account["otp"]).now()}
        ).status_code
        == 401
    )


def test_hosted_requires_configuration(monkeypatch):
    monkeypatch.setattr(config, "origin", "http://localhost")
    with pytest.raises(RuntimeError):
        config.hosted_settings()


def test_no_password_in_validation_error():
    c = TestClient(app)
    r = c.post(base + "login", json={"password": "private-entry"})
    assert r.status_code == 422 and "private-entry" not in r.text
    assert "no-store" in r.headers["cache-control"]
