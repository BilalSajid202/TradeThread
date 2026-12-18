import json

from ..core.common import require
from ..database.db import run


def workspace(db, actor, oid):
    row = run(
        db,
        "SELECT version,payload FROM revisions WHERE tenant=:tenant AND id=:oid ORDER BY version DESC LIMIT 1",
        tenant=actor.tenant,
        oid=oid,
    ).first()
    require(row, "Record unavailable", 404)
    return dict(id=oid, version=row.version, **json.loads(row.payload))
