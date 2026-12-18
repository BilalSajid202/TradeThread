from fastapi import FastAPI

from .audit import routes as audit
from .auth import routes as auth
from .documents import routes as documents
from .evidence import routes as evidence
from .evidence import search
from .finance import routes as finance
from .notifications import routes as notifications
from .operations import reports
from .orders import routes as orders

app = FastAPI(title="TradeThread • synthetic only")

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
