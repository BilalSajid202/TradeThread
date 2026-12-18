# Windows staging

The local deployment binds a built Next.js frontend and FastAPI to https://127.0.0.1:9443. PostgreSQL runs in Docker on 127.0.0.1:55432 with a dedicated volume. Windows Defender checks uploads. This is a synthetic-only rehearsal. The generated password and TOTP material share a Windows account for convenience. They do not provide independent custody of the factors.

From the repository root use Windows PowerShell with Git for Windows, Python 3.12, Node 22, Defender and Docker Desktop running Linux containers. The root README covers Python and npm dependency installation.

```powershell
.\infra\build-web.ps1
.\infra\start.ps1
.venv\Scripts\python.exe -m infra.check
.venv\Scripts\python.exe -m infra.access sialkot-sara
```

Run the last command only in a private interactive terminal. Enter the password and six-digit code in the staging sign-in form. Each code is single-use for a 30-second interval. Use the setup key to enroll a test authenticator. Replace sara with ali, noor, hina, farah, mina, zain or omar to test other roles. Do not enter real customer or banking data.

The generated 90-day certificate is self-signed. Compare the displayed certificate to the local file before using this test origin. No global trust changes are made. To show its fingerprint use `.venv\Scripts\python.exe -c "import hashlib,ssl,pathlib; print(hashlib.sha256(ssl.PEM_cert_to_DER_cert(pathlib.Path('.staging/localhost.pem').read_text())).hexdigest())"`. The readiness probe pins the local certificate.

Use `.\infra\stop.ps1` to stop only this stack. The volume and the private .staging directory persist. To update, stop, rebuild and start. After reboot start Docker Desktop and run start.ps1. Keep .staging outside source control and retain the original database secrets when reusing the volume. The application role has no update or delete privileges on history, audit or document artifacts. The bootstrap account performs migrations. The loopback staging database uses a local connection without verified TLS.

See [deployment security](security.md) for protected configuration and [recovery](recovery.md) for release gates. The separate development stack on ports 3000/8000 uses demo passwords. CI tests must use an isolated test database.
