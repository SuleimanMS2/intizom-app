import os
import tempfile
from pathlib import Path

# Testlar alohida vaqtinchalik SQLite bazada ishlaydi (app import qilinishidan oldin)
_tmp = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.as_posix()}"
os.environ["EMAIL_DNS_CHECK"] = "0"  # testlar tarmoqqa chiqmaydi
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


def register(client: TestClient, email: str = "ali@example.com") -> dict[str, str]:
    r = client.post(
        "/api/auth/register", json={"name": "Ali", "email": email, "password": "parol123"}
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
