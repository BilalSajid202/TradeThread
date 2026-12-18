"""Synthetic staging recovery drill. Keep dumps in memory and restore into isolated tmpfs."""

import secrets
import subprocess
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose", "-f", "infra/compose.yaml"]
CHECK = """SELECT (SELECT count(*) FROM revisions),
 (SELECT count(*) FROM audit),
 (SELECT count(*) FROM orders),
 (SELECT count(*) FROM artifacts),
 (SELECT count(*) FROM artifacts WHERE encode(sha256(decode(content,'base64')),'hex')<>sha),
 (SELECT count(*) FROM bank_evidence),
 (SELECT coalesce(sum(amount::numeric),0) FROM bank_evidence),
 (SELECT count(*) FROM orders o LEFT JOIN revisions r ON r.id=o.id AND r.tenant=o.tenant AND r.version=o.version WHERE r.id IS NULL);"""


def invoke(args, data=None):
    return subprocess.run(
        args, cwd=ROOT, input=data, capture_output=True, timeout=90, check=True
    ).stdout.strip()


def drill():
    start = time.monotonic()
    live = [*COMPOSE, "exec", "-T", "database"]
    query = ["psql", "-XAt", "-U", "postgres", "-d", "tradethread", "-c", CHECK]
    expected = invoke(live + query)
    # Never print, serialize or log the dump. Skip active sessions.
    backup = subprocess.run(
        live
        + [
            "pg_dump",
            "-U",
            "postgres",
            "-Fc",
            "--exclude-table-data=public.sessions",
            "tradethread",
        ],
        capture_output=True,
        check=True,
        timeout=90,
        cwd=ROOT,
    ).stdout
    image = invoke([*COMPOSE, "images", "-q", "database"]).decode().splitlines()[0]
    name = "tradethread-drill-" + uuid4().hex
    import os

    env = {**os.environ, "POSTGRES_PASSWORD": secrets.token_urlsafe(32)}
    subprocess.run(
        [
            "docker",
            "run",
            "-d",
            "--rm",
            "--name",
            name,
            "--network",
            "none",
            "--tmpfs",
            "/var/lib/postgresql/data:rw,size=384m",
            "-e",
            "POSTGRES_PASSWORD",
            "-e",
            "POSTGRES_DB=tradethread",
            image,
        ],
        check=True,
        env=env,
        capture_output=True,
    )
    try:
        target = ["docker", "exec", "-i", name]
        for _ in range(45):
            ready = subprocess.run(
                target
                + [
                    "pg_isready",
                    "-h",
                    "127.0.0.1",
                    "-U",
                    "postgres",
                    "-d",
                    "tradethread",
                ],
                check=False,
                capture_output=True,
                timeout=10,
            )
            if ready.returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("Temporary database was not ready")
        invoke(
            target
            + [
                "pg_restore",
                "-U",
                "postgres",
                "-d",
                "tradethread",
                "--no-owner",
                "--no-acl",
                "--exit-on-error",
            ],
            backup,
        )
        actual = invoke(target + query)
        fields = actual.split(b"|")
        if (
            expected != actual
            or fields[4] != b"0"
            or fields[7] != b"0"
            or not int(fields[3])
        ):
            raise RuntimeError(
                "Restore mismatch, invalid document hash or no test documents"
            )
        print(
            f"PASS restore · {int(fields[0])} revisions · {int(fields[3])} files · {time.monotonic() - start:.1f} seconds"
        )
    finally:
        invoke(["docker", "stop", "-t", "5", name])


if __name__ == "__main__":
    drill()
