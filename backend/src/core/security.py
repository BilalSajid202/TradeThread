from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse

from . import config


class Boundary:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)

        async def secured(message):
            if message["type"] == "http.response.start":
                out = MutableHeaders(scope=message)
                out["Cache-Control"] = "private, no-store"
                out["X-Content-Type-Options"] = "nosniff"
                out["Referrer-Policy"] = "no-referrer"
                out["Content-Security-Policy"] = (
                    "default-src 'none'; frame-ancestors 'none'"
                )
                if config.hosted:
                    out["Strict-Transport-Security"] = "max-age=31536000"
            await send(message)

        async def reject(code, msg):
            await JSONResponse({"detail": msg}, status_code=code)(
                scope, receive, secured
            )

        if scope["method"] not in {"GET", "HEAD", "OPTIONS"}:
            if config.hosted and headers.get("origin") != config.origin:
                return await reject(403, "Untrusted origin")
            if headers.get("sec-fetch-site") == "cross-site":
                return await reject(403, "Cross-site write denied")
            limit = 21_000_000 if scope["path"].endswith("/files") else 1_000_000
            size = headers.get("content-length", "")
            if not size.isdecimal() or int(size) > limit:
                return await reject(413, "Missing or excessive request length")
        await self.app(scope, receive, secured)
