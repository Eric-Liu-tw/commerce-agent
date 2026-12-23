import os
from collections.abc import Iterator

# 測試使用假的密鑰和獨立的資料庫，不會碰到開發用的資料。要在匯入 app 之前設定。
os.environ["GOOGLE_CLIENT_ID"] = "test-client-id"
os.environ["GOOGLE_CLIENT_SECRET"] = "test-client-secret"
os.environ["JWT_SECRET"] = "test-secret-" * 4
os.environ["PUBLIC_URL"] = "https://testserver"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.orm import Session

from app.config import settings

TEST_DATABASE = "commerce_test"
dev_url = make_url(settings.database_url)
settings.database_url = dev_url.set(database=TEST_DATABASE).render_as_string(hide_password=False)

from app.db import engine, get_db
from app.main import app


@pytest.fixture(scope="session")
def migrated_database() -> None:
    """建立測試資料庫，並用真正的 Migration 建立資料表。"""
    # CREATE DATABASE 不能在 transaction 裡執行，所以用 AUTOCOMMIT。
    admin_engine = create_engine(dev_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {TEST_DATABASE} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {TEST_DATABASE}"))
    admin_engine.dispose()
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture
def db(migrated_database: None) -> Iterator[Session]:
    """每個測試結束後 rollback，所以測試之間不會互相影響。"""
    with engine.connect() as connection:
        transaction = connection.begin()
        # 程式裡的 commit 只會結束 savepoint，外層的 transaction 仍然可以取消。
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    # 用 https，測試的瀏覽器才會送出 Secure cookie。
    with TestClient(app, base_url="https://testserver", follow_redirects=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()
