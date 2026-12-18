import time

from ..core.common import digest, require
from ..database.db import run


def user(db, request):
    actor = (
        run(
            db,
            "SELECT id,role,tenant FROM staff JOIN sessions ON member=id WHERE token=:token AND expires>:clock AND enabled=1",
            token=digest(request.cookies.get("tt", "")),
            clock=int(time.time()),
        )
        .mappings()
        .first()
    )
    require(actor, "Sign in again", 401)
    return actor


def allowed(db, actor, action):
    require(
        run(
            db,
            "SELECT 1 FROM grants_by_action WHERE role=:role AND action=:action",
            role=actor.role,
            action=action,
        ).first(),
        "Permission denied",
        403,
    )
