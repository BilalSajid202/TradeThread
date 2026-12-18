import base64
import hashlib
import sqlite3

import pytest
from test_workspace import base, client, create, engine, run


def test_private_read_and_revocation():
    sales = client("sialkot-sara")
    create(sales)
    assert sales.get(base + "collections?export=true").status_code == 403
    assert sales.post(base + "logout").status_code == 200
    assert sales.get(base + "orders").status_code == 401


def test_sqlite_recovery(tmp_path):
    if engine.dialect.name != "sqlite":
        pytest.skip("Separate managed PostgreSQL recovery drill required")
    c = client("sialkot-sara")
    oid = create(c)
    with engine.connect() as db, sqlite3.connect(tmp_path / "restored.db") as restored:
        before = run(db, "SELECT count(*) FROM revisions").scalar()
        db.connection.driver_connection.backup(restored)
        assert restored.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert (
            restored.execute("SELECT count(*) FROM revisions").fetchone()[0] == before
        )
        assert restored.execute(
            "SELECT version FROM orders WHERE id=?", (oid,)
        ).fetchone() == (1,)
        for sha, content in restored.execute("SELECT sha,content FROM artifacts"):
            assert hashlib.sha256(base64.b64decode(content)).hexdigest() == sha
    restored.close()
