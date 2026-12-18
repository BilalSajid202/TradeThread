import time

from ..core import config
from ..core.common import digest, require
from ..database.db import run
from .credentials import binding


def user(db, request):
    actor = (
        run(
            db,
            "SELECT id,role,tenant,binding FROM staff JOIN sessions ON member=id WHERE token=:token AND expires>:clock AND enabled=1",
            token=digest(request.cookies.get(config.cookie, "")),
            clock=int(time.time()),
        )
        .mappings()
        .first()
    )
    require(actor and actor.binding == binding(actor), "Sign in again", 401)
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
