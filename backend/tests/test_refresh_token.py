"""步驟 2 的練習：consume_refresh_token。只跑這個檔案：uv run pytest tests/test_refresh_token.py"""

import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.db import SessionLocal
from app.modules.identity import service, tokens
from app.modules.identity.models import RefreshToken, User


@pytest.fixture
def user_id(db: Session) -> int:
    user = User(display_name="小明")
    db.add(user)
    db.flush()
    return user.id


def is_filled(db: Session, column: InstrumentedAttribute, token: str) -> bool:
    find = select(column).where(RefreshToken.token_hash == tokens.hash_token(token))
    return db.scalars(find).one() is not None


def test_valid_token_works_once(db: Session, user_id: int) -> None:
    token = service.issue_tokens(db, user_id).refresh_token

    assert service.consume_refresh_token(db, tokens.hash_token(token)) == user_id
    assert is_filled(db, RefreshToken.used_at, token)
    assert service.consume_refresh_token(db, tokens.hash_token(token)) is None


def test_consuming_one_token_keeps_the_others(db: Session, user_id: int) -> None:
    phone = service.issue_tokens(db, user_id).refresh_token
    laptop = service.issue_tokens(db, user_id).refresh_token

    service.consume_refresh_token(db, tokens.hash_token(phone))
    assert not is_filled(db, RefreshToken.used_at, laptop)


def test_unknown_token_is_rejected(db: Session, user_id: int) -> None:
    assert service.consume_refresh_token(db, tokens.hash_token("unknown")) is None


def test_expired_token_is_rejected(db: Session, user_id: int) -> None:
    token = service.issue_tokens(db, user_id).refresh_token
    db.execute(update(RefreshToken).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))

    assert service.consume_refresh_token(db, tokens.hash_token(token)) is None


def test_revoked_token_is_rejected(db: Session, user_id: int) -> None:
    token = service.issue_tokens(db, user_id).refresh_token
    service.logout(db, token)

    assert service.consume_refresh_token(db, tokens.hash_token(token)) is None


def use_cookie(client: TestClient, token: str) -> None:
    client.cookies.clear()
    client.cookies.set("refresh_token", token, domain="testserver.local", path="/api/auth")


def test_reused_token_revokes_every_login(client: TestClient, db: Session, user_id: int) -> None:
    stolen = service.issue_tokens(db, user_id).refresh_token
    use_cookie(client, stolen)
    assert client.post("/api/auth/refresh").status_code == 200
    newest = client.cookies["refresh_token"]

    minute_ago = datetime.now(UTC) - timedelta(minutes=1)
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == tokens.hash_token(stolen))
        .values(used_at=minute_ago)
    )
    use_cookie(client, stolen)
    assert client.post("/api/auth/refresh").status_code == 401
    assert is_filled(db, RefreshToken.revoked_at, newest)

    # 重新登入後，已作廢的舊 token 再出現，不會影響新的登入。
    after_login = service.issue_tokens(db, user_id).refresh_token
    use_cookie(client, stolen)
    assert client.post("/api/auth/refresh").status_code == 401
    assert not is_filled(db, RefreshToken.revoked_at, after_login)


def test_page_reloaded_before_receiving_new_token(
    client: TestClient, db: Session, user_id: int
) -> None:
    token = service.issue_tokens(db, user_id).refresh_token
    use_cookie(client, token)
    assert client.post("/api/auth/refresh").status_code == 200

    use_cookie(client, token)
    assert client.post("/api/auth/refresh").status_code == 200


def test_logout_revokes_token(client: TestClient, db: Session, user_id: int) -> None:
    token = service.issue_tokens(db, user_id).refresh_token
    use_cookie(client, token)

    assert client.post("/api/auth/logout").status_code == 204
    assert is_filled(db, RefreshToken.revoked_at, token)
    assert "refresh_token" not in client.cookies


@pytest.fixture
def committed_token(migrated_database: None) -> Iterator[str]:
    """真的寫進資料庫的 token，因為下面的測試需要兩個獨立的 transaction。"""
    with SessionLocal() as db:
        user = User(display_name="小明")
        db.add(user)
        db.flush()
        user_id = user.id
        token = service.issue_tokens(db, user_id).refresh_token
        db.commit()
    yield token
    with SessionLocal() as db:
        db.execute(delete(RefreshToken).where(RefreshToken.user_id == user_id))
        db.execute(delete(User).where(User.id == user_id))
        db.commit()


def test_two_requests_at_the_same_time_only_one_wins(committed_token: str) -> None:
    token_hash = tokens.hash_token(committed_token)

    def second_request() -> int | None:
        with SessionLocal() as db:
            result = service.consume_refresh_token(db, token_hash)
            db.commit()
            return result

    with SessionLocal() as first, ThreadPoolExecutor() as pool:
        # 第一個請求已經用掉 token，但還沒 commit，這時第二個請求進來。
        assert service.consume_refresh_token(first, token_hash) is not None
        second = pool.submit(second_request)
        time.sleep(0.5)
        first.commit()
        assert second.result(timeout=5) is None
