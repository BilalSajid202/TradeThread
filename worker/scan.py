import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import HTTPException


def scan(raw):
    scanner = os.getenv("UPLOAD_SCANNER")
    if not scanner or not Path(scanner).is_absolute():
        raise HTTPException(503, "Upload scanner unavailable")
    try:
        with TemporaryDirectory(prefix="tt-quarantine-") as folder:
            target = Path(folder) / "source.bin"
            target.write_bytes(raw)
            flags = (
                ["-Scan", "-ScanType", "3", "-File", str(target), "-DisableRemediation"]
                if Path(scanner).name.lower() == "mpcmdrun.exe"
                else ["--no-summary", str(target)]
            )
            status = subprocess.run(
                [scanner, *flags], check=False, capture_output=True, timeout=45
            )
            if status.returncode != 0 or not target.is_file():
                raise HTTPException(422, "File did not pass scanning")
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HTTPException(503, "Upload scanner unavailable") from exc
