from pathlib import Path

from sqlalchemy import create_engine, text

from ..core.config import accounts, hosted, url

engine = create_engine(url, hide_parameters=True, pool_pre_ping=hosted)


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
        if hosted:
            for member, account in accounts.items():
                run(
                    db,
                    "INSERT INTO tenants VALUES (:t) ON CONFLICT DO NOTHING",
                    t=account["tenant"],
                )
                run(
                    db,
                    "INSERT INTO staff(id,tenant,role) VALUES (:id,:t,:role) ON CONFLICT DO NOTHING",
                    id=member,
                    t=account["tenant"],
                    role=account["role"],
                )
                if not run(
                    db,
                    "SELECT 1 FROM staff WHERE id=:id AND tenant=:t AND role=:role",
                    id=member,
                    t=account["tenant"],
                    role=account["role"],
                ).first():
                    raise RuntimeError(
                        "Identity mismatch. Reconcile staff grants before deployment"
                    )
            return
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
