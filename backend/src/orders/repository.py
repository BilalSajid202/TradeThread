import json

from ..core.common import require
from ..database.db import run
from ..operations.tasks import assess
from ..trade.rules import checklist


def workspace(db, actor, oid):
    row = run(
        db,
        "SELECT version,payload FROM revisions WHERE tenant=:tenant AND id=:oid ORDER BY version DESC LIMIT 1",
        tenant=actor.tenant,
        oid=oid,
    ).first()
    require(row, "Record unavailable", 404)
    state = json.loads(row.payload)
    if state.get("agreement"):
        state["checklist"] = checklist(db, actor, state)
    state["risk"] = assess(state)
    return dict(id=oid, version=row.version, **state)
