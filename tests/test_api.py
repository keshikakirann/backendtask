import os
import tempfile
from decimal import Decimal

os.environ["COMPANY_A_API_KEY"] = "a" * 32
os.environ["COMPANY_B_API_KEY"] = "b" * 32
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")

import pytest
from fastapi.testclient import TestClient

from app import db, main
from app.fx import FXError

client = TestClient(main.app)
A = {"X-API-Key": "a" * 32}
B = {"X-API-Key": "b" * 32}


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    monkeypatch.setattr(main, "get_rate",
                        lambda *args: (Decimal("0.5"), "2026-12-24"))


def convert(amount="100"):
    return client.post("/convert", headers=A,
                       json={"amount": amount, "source": "USD"})


def test_wrong_key_is_rejected():
    assert client.get("/audit", headers={"X-API-Key": "nope"}).status_code == 401


def test_conversion_and_tenant_isolation():
    assert convert().json()["result"] == "50.00"
    assert len(client.get("/audit", headers=A).json()) == 1
    assert client.get("/audit", headers=B).json() == []


def test_rounds_half_up():
    assert convert("0.01").json()["result"] == "0.01"


def test_invalid_request_is_logged():
    assert convert("-5").status_code == 422
    assert client.get("/audit", headers=A).json()[0]["status"] == "FAILED"


def test_upstream_timeout_is_logged(monkeypatch):
    def timeout(*args):
        raise FXError("UPSTREAM_TIMEOUT", 504)

    monkeypatch.setattr(main, "get_rate", timeout)
    assert convert().status_code == 504
    record = client.get("/audit", headers=A).json()[0]
    assert record["error_code"] == "UPSTREAM_TIMEOUT"