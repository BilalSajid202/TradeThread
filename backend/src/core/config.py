import base64
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy.engine import make_url

stage = os.getenv("STAGE", "local")
hosted = stage in {"staging", "production"}
if stage not in {"local", "test", "staging", "production"}:
    raise RuntimeError("Unknown STAGE")
origin = os.getenv("PUBLIC_ORIGIN", "")


def read_secret(name):
    path = os.getenv(name + "_FILE")
    if not path:
        raise RuntimeError(f"{name}_FILE is required")
    return Path(path).read_text(encoding="utf-8-sig").strip()


def hosted_settings():
    site = urlsplit(origin)
    if (
        site.scheme != "https"
        or not site.hostname
        or origin != "https://" + site.netloc
        or site.username
    ):
        raise RuntimeError("Set PUBLIC_ORIGIN to a single HTTPS origin")
    db = read_secret("DATABASE_URL")
    parsed = make_url(db)
    if parsed.drivername != "postgresql+psycopg" or not parsed.password:
        raise RuntimeError("Protected deployments require PostgreSQL credentials")
    if parsed.query.get("sslmode") != "verify-full" and not (
        stage == "staging" and parsed.host in {"127.0.0.1", "localhost"}
    ):
        raise RuntimeError("Use a verified TLS connection to PostgreSQL")
    accounts = json.loads(read_secret("IDENTITIES"))
    if not accounts:
        raise RuntimeError("Provision at least one identity")
    for name, item in accounts.items():
        if (
            not name
            or not item["tenant"]
            or item["role"]
            not in {
                "Sales",
                "Procurement",
                "Documentation",
                "Manager",
                "Reviewer",
                "Finance",
                "Auditor",
            }
            or not item["hash"].startswith("$argon2id$")
            or len(base64.b32decode(item["otp"])) < 20
        ):
            raise RuntimeError("Invalid identity configuration")
    return db, accounts


cookie = "__Host-tt" if hosted else "tt"
url, accounts = (
    hosted_settings()
    if hosted
    else (os.getenv("DATABASE_URL", "sqlite:///synthetic.db"), {})
)
