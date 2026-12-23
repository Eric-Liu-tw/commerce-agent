from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import get_db
from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_ok_when_database_responds(client: TestClient) -> None:
    """需要先啟動 PostgreSQL：docker compose up -d"""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_503_when_database_is_down(client: TestClient) -> None:
    # port 1 沒有資料庫，用來模擬連不上的情況。
    broken_engine = create_engine("postgresql+psycopg://x:x@127.0.0.1:1/x")

    def broken_db() -> Iterator[Session]:
        with Session(broken_engine) as db:
            yield db

    app.dependency_overrides[get_db] = broken_db
    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unavailable"}
