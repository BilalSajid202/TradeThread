import json
import ssl
import time
from urllib.request import urlopen

from .provision import PRIVATE, SITE


def check():
    context = ssl.create_default_context(cafile=str(PRIVATE / "localhost.pem"))
    for _ in range(20):
        try:
            with urlopen(
                SITE + "/api/v1/ready", context=context, timeout=3
            ) as response:
                if json.load(response) == {
                    "staging": True,
                    "ready": True,
                    "live": False,
                }:
                    print("Verified local TLS and restricted database connection", SITE)
                    return
        except OSError:
            time.sleep(1)
    raise SystemExit("Local staging unavailable")


if __name__ == "__main__":
    check()
