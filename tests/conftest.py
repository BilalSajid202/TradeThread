import os
import tempfile
from pathlib import Path

temp = tempfile.TemporaryDirectory()
os.environ["STAGE"] = "test"
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "sqlite:///" + str(Path(temp.name) / "test.db")
)


def pytest_sessionfinish(session, exitstatus):
    from api.db import engine

    engine.dispose()
    temp.cleanup()
