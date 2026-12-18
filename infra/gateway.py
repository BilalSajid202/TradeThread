"""Loopback TLS gateway for the built web client and the synthetic staging API."""

import base64
import hashlib
import mimetypes
import re
import time
from collections import deque

import uvicorn
from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse
from starlette.staticfiles import StaticFiles

from .provision import PRIVATE, ROOT, configure

configure()
from backend.src.database.db import engine, run
from backend.src.main import app as api

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
out = ROOT / "web" / ".stage-build" / "out"
assets = StaticFiles(directory=out, html=True)
inline = re.findall(
    rb"<script[^>]*>(.*?)</script>", (out / "index.html").read_bytes(), re.DOTALL
)
hashes = " ".join(
    "'sha256-" + base64.b64encode(hashlib.sha256(code).digest()).decode() + "'"
    for code in inline
    if code
)
policy = f"default-src 'self'; script-src 'self' {hashes}; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
attempts = deque()


@api.get("/api/v1/ready")
def ready():
    with engine.connect() as db:
        ok = run(
            db,
            "SELECT current_user='tt_app' AND NOT has_table_privilege(current_user,'audit','DELETE') AND EXISTS(SELECT 1 FROM migrations WHERE name='008_auth.sql')",
        ).scalar()
    return JSONResponse(
        {"staging": True, "ready": ok, "live": False}, status_code=200 if ok else 503
    )


async def gateway(scope, receive, send):
    if scope["type"] != "http" or scope["path"].startswith("/api/"):
        if scope.get("path") == "/api/v1/login":
            clock = time.monotonic()
            while attempts and attempts[0] < clock - 60:
                attempts.popleft()
            if len(attempts) >= 40:
                return await JSONResponse(
                    {"detail": "Login rate limited"}, status_code=429
                )(scope, receive, send)
            attempts.append(clock)
        return await api(scope, receive, send)

    async def secure(message):
        if message["type"] == "http.response.start":
            headers = MutableHeaders(scope=message)
            headers["Content-Security-Policy"] = policy
            headers["Referrer-Policy"] = "no-referrer"
            headers["X-Content-Type-Options"] = "nosniff"
            headers["Cache-Control"] = "no-store"
        await send(message)

    return await assets(scope, receive, secure)


if __name__ == "__main__":
    uvicorn.run(
        gateway,
        host="127.0.0.1",
        port=9443,
        ssl_certfile=str(PRIVATE / "localhost.pem"),
        ssl_keyfile=str(PRIVATE / "localhost.key"),
        proxy_headers=False,
        access_log=False,
    )
