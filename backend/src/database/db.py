import os
from pathlib import Path

from sqlalchemy import create_engine, text

stage = os.getenv("STAGE", "local")
if stage not in {"local", "test", "staging"}:
    raise RuntimeError("Live use disabled")
url = os.environ.get("DATABASE_URL", "sqlite:///synthetic.db")
if stage == "staging" and not url.startswith("postgresql+psycopg://"):
    raise RuntimeError("Staging requires PostgreSQL")
engine = create_engine(url)


def run(db, sql, **params):
    return db.execute(text(sql), params)


def migrate():
    with engine.begin() as db:
        if db.dialect.name == "sqlite":
            db.exec_driver_sql("BEGIN IMMEDIATE")
        run(db, "CREATE TABLE IF NOT EXISTS migrations(name TEXT PRIMARY KEY)")
        for path in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
            if run(
                db, "SELECT name FROM migrations WHERE name=:name", name=path.name
            ).first():
                continue
            for statement in path.read_text(encoding="utf-8-sig").split(";"):
                if statement.strip():
                    run(db, statement)
            run(db, "INSERT INTO migrations VALUES (:name)", name=path.name)
        for tenant in ("sialkot", "other"):
            run(db, "INSERT INTO tenants VALUES (:t) ON CONFLICT DO NOTHING", t=tenant)
            for name, role in {
                "sara": "Sales",
                "ali": "Sales",
                "mina": "Manager",
                "omar": "Auditor",
                "farah": "Finance",
                "noor": "Procurement",
                "zain": "Documentation",
                "hina": "Reviewer",
            }.items():
                run(
                    db,
                    "INSERT INTO staff(id,tenant,role) VALUES (:id,:t,:role) ON CONFLICT DO NOTHING",
                    id=tenant + "-" + name,
                    t=tenant,
                    role=role,
                )


if __name__ == "__main__":
    migrate()
