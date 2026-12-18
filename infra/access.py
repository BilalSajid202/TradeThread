"""Run interactively, never in CI or a shared terminal."""

import json
import sys
from pathlib import Path

import pyotp

if __name__ == "__main__":
    if not sys.stdout.isatty():
        raise SystemExit("Open a private terminal for enrollment")
    member = sys.argv[1] if len(sys.argv) > 1 else "sialkot-sara"
    folder = Path(__file__).resolve().parents[1] / ".staging"
    accounts = json.loads((folder / "identities.json").read_text(encoding="utf-8"))
    if member not in accounts:
        raise SystemExit("Select a staging account")
    print("Staging only", member)
    print("Password", (folder / (member + ".password")).read_text(encoding="ascii"))
    print("Authenticator setup key", accounts[member]["otp"])
    print("Current staging code", pyotp.TOTP(accounts[member]["otp"]).now())
