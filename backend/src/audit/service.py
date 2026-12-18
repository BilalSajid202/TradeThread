from ..core.common import now, uid
from ..database.db import run


def audit(db, actor, action, resource, outcome):
    run(
        db,
        "INSERT INTO audit VALUES (:tenant,:event,:id,:at,:action,:resource,:outcome)",
        **actor,
        event=uid(),
        at=now(),
        action=action,
        resource=resource,
        outcome=outcome,
    )
