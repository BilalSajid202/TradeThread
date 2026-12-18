import secrets

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from ..core import config
from ..core.common import digest
from ..database.db import run

hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe()) if config.hosted else ""


def binding(actor):
    info = config.accounts.get(actor.id, {})
    return digest(
        "|".join(
            [
                config.stage,
                actor.id,
                actor.tenant,
                actor.role,
                info.get("hash", ""),
                info.get("otp", ""),
            ]
        )
    )


def authenticate(db, actor, password, otp, clock):
    if not config.hosted:
        return bool(actor and secrets.compare_digest(password.encode(), b"demo"))
    info = config.accounts.get(actor.id) if actor else None
    if info:
        # The upsert serializes attempts across workers and survives restarts.
        row = run(
            db,
            """INSERT INTO login_guard VALUES (:id,1,:end,-1)
        ON CONFLICT(member) DO UPDATE SET
        attempts=CASE WHEN login_guard.reset_at<=:clock THEN 1 ELSE login_guard.attempts+1 END,
        reset_at=CASE WHEN login_guard.reset_at<=:clock THEN :end ELSE login_guard.reset_at END
        RETURNING attempts,last_code""",
            id=actor.id,
            end=clock + 300,
            clock=clock,
        ).first()
        if row.attempts > 5:
            return False
    try:
        hasher.verify(info["hash"] if info else dummy, password)
    except (VerificationError, InvalidHashError):
        return False
    if not info or info["tenant"] != actor.tenant or info["role"] != actor.role:
        return False
    step = clock // 30
    if row.last_code >= step or not pyotp.TOTP(info["otp"]).verify(otp, for_time=clock):
        return False
    run(
        db,
        "UPDATE login_guard SET attempts=0,last_code=:step WHERE member=:id",
        id=actor.id,
        step=step,
    )
    return True
