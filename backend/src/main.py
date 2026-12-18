from fastapi import FastAPI

from .audit import routes as audit
from .auth import routes as auth
from .documents import routes as documents
from .evidence import routes as evidence
from .finance import routes as finance
from .notifications import routes as notifications
from .orders import routes as orders

app = FastAPI(title="TradeThread • synthetic only")

for module in (documents, auth, audit, evidence, finance, notifications, orders):
    app.include_router(module.app)
