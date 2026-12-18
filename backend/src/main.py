from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .audit import routes as audit
from .auth import routes as auth
from .core.config import hosted
from .core.security import Boundary
from .documents import routes as documents
from .evidence import routes as evidence
from .evidence import search
from .finance import routes as finance
from .notifications import routes as notifications
from .operations import reports
from .orders import routes as orders

app = FastAPI(
    title="TradeThread • synthetic only",
    openapi_url=None if hosted else "/openapi.json",
)
app.add_middleware(Boundary)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse({"detail": "Invalid request fields"}, status_code=422)


for module in (
    reports,
    search,
    documents,
    auth,
    audit,
    evidence,
    finance,
    notifications,
    orders,
):
    app.include_router(module.app)
