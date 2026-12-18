# TradeThread

A synthetic export operations workspace for testing how buyer changes affect an order. Live use is disabled. [SRS and delivery gates](TradeThread-SRS.md) · [Discovery register](discovery/README.md) · [Environment guide](infra/README.md)

Open discovery/index.html in a browser to try the 1,000 → 1,200 training ball amendment without installing dependencies.

## Run the workspace

Use Python 3.12 and Node 22. From the repository root in PowerShell run

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m api.db
.venv\Scripts\python.exe -m uvicorn api.main:app
```

In a second terminal run

```powershell
npm.cmd ci --prefix web
npm.cmd run dev --prefix web
```

Open http://127.0.0.1:3000 in two independent browser profiles. Use sialkot-sara and sialkot-ali with local password demo. Create an enquiry in one and edit it in the other. Try saving competing changes. Use sialkot-omar to inspect the audit API. Never expose the local demo to the network or enter real customer data.

## Verify

Run `node --test discovery/impact.test.js` and `.venv\Scripts\python.exe -m pytest -q`. With both servers running, use `cd web`, `npx.cmd tsc --noEmit` and `npx.cmd playwright test`. Browser tests use Edge on Windows and Playwright Chromium on Linux.

The application uses Next.js, TypeScript, FastAPI and SQLAlchemy. Local SQLite and staging PostgreSQL share versioned migrations. The server enforces permissions and version checks in the write path. No agent framework is required for these deterministic operations.
