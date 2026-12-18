"""Create synthetic staging identities and provision only the dedicated local database."""

import json
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

import psycopg
import pyotp
from argon2 import PasswordHasher
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / ".staging"
ROLES = {
    "sara": "Sales",
    "ali": "Sales",
    "mina": "Manager",
    "noor": "Procurement",
    "hina": "Reviewer",
    "zain": "Documentation",
    "farah": "Finance",
    "omar": "Auditor",
}
SITE = "https://127.0.0.1:9443"


def secret(name):
    path = PRIVATE / name
    if not path.exists():
        with path.open("x", encoding="ascii") as f:
            f.write(secrets.token_urlsafe(32))
    return path.read_text(encoding="ascii")


def configure():
    os.environ.update(
        STAGE="staging",
        PUBLIC_ORIGIN=SITE,
        IDENTITIES_FILE=str(PRIVATE / "identities.json"),
        DATABASE_URL_FILE=str(PRIVATE / "runtime.url"),
        UPLOAD_SCANNER=str(
            Path(os.environ["ProgramFiles"]) / "Windows Defender" / "MpCmdRun.exe"
        ),
        OCR_ENGINE="offline",
        NODE_BINARY=shutil.which("node") or "node",
    )


def bootstrap():
    if not PRIVATE.is_dir() or PRIVATE.is_symlink():
        raise RuntimeError("Create protected staging directory first")
    admin = secret("db_admin")
    password = secret("db_app")
    for filename, role, pw in [
        ("migration", "postgres", admin),
        ("runtime", "tt_app", password),
    ]:
        (PRIVATE / (filename + ".url")).write_text(
            f"postgresql+psycopg://{role}:{pw}@127.0.0.1:55432/tradethread",
            encoding="ascii",
        )
    file = PRIVATE / "identities.json"
    if not file.exists():
        accounts = {}
        for tenant in ("sialkot", "other"):
            for person, role in ROLES.items():
                member = tenant + "-" + person
                accounts[member] = {
                    "tenant": tenant,
                    "role": role,
                    "hash": PasswordHasher().hash(secret(member + ".password")),
                    "otp": pyotp.random_base32(),
                }
        with file.open("x", encoding="utf-8") as f:
            json.dump(accounts, f)
    openssl = shutil.which("openssl") or str(
        Path(shutil.which("git")).resolve().parents[1]
        / "mingw64"
        / "bin"
        / "openssl.exe"
    )
    if not (PRIVATE / "localhost.pem").exists():
        subprocess.run(
            [
                openssl,
                "req",
                "-config",
                str(
                    Path(shutil.which("git")).resolve().parents[1]
                    / "mingw64"
                    / "etc"
                    / "ssl"
                    / "openssl.cnf"
                ),
                "-x509",
                "-newkey",
                "rsa:3072",
                "-nodes",
                "-days",
                "90",
                "-keyout",
                str(PRIVATE / "localhost.key"),
                "-out",
                str(PRIVATE / "localhost.pem"),
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=IP:127.0.0.1,DNS:localhost",
                "-addext",
                "basicConstraints=critical,CA:FALSE",
            ],
            check=True,
            stderr=None,
        )
    subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            "infra/compose.yaml",
            "up",
            "-d",
            "--wait",
            "--pull",
            "missing",
        ],
        check=True,
    )
    configure()
    env = {**os.environ, "DATABASE_URL_FILE": str(PRIVATE / "migration.url")}
    subprocess.run(
        [sys.executable, "-m", "backend.src.database.db"], env=env, check=True
    )
    with psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname="tradethread",
        user="postgres",
        password=admin,
    ) as db:
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname='tt_app'").fetchone():
            db.execute(
                sql.SQL("CREATE ROLE tt_app LOGIN PASSWORD {}").format(
                    sql.Literal(password)
                )
            )
        db.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        db.execute("GRANT USAGE ON SCHEMA public TO tt_app")
        db.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO tt_app")
        db.execute("""GRANT INSERT ON sessions, login_guard, parties, orders, revisions, evidence, audit, outbox, retries,
         invoices, pools, stock_moves, check_costs, calculations, artifacts, rule_editions, bank_evidence TO tt_app""")
        db.execute("GRANT UPDATE ON orders, pools, login_guard TO tt_app")
        db.execute("GRANT DELETE ON sessions TO tt_app")
    print("Staging database ready")


if __name__ == "__main__":
    bootstrap()
