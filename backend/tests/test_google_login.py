"""從頭到尾走一次登入流程。只有 Google 的回應是假的。"""

import time
from urllib.parse import parse_qs, urlsplit

import httpx2
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.identity import google
from app.modules.identity.models import RefreshToken, User

google_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeGoogle:
    """假裝是 Google，回傳用測試金鑰簽的 ID Token。"""

    def __init__(self) -> None:
        self.claims: dict = {"sub": "google-123", "name": "小明"}
        self.signing_key = google_key
        self.nonce = ""

    def post(self, url: str, *, data: dict, timeout: int) -> httpx2.Response:
        now = int(time.time())
        claims = {
            "iss": "https://accounts.google.com",
            "aud": "test-client-id",
            "iat": now,
            "exp": now + 3600,
            "nonce": self.nonce,
            **self.claims,
        }
        id_token = jwt.encode(claims, self.signing_key, algorithm="RS256")
        return httpx2.Response(
            200, json={"id_token": id_token}, request=httpx2.Request("POST", url)
        )


@pytest.fixture
def fake_google(monkeypatch: pytest.MonkeyPatch) -> FakeGoogle:
    class FakeKey:
        key = google_key.public_key()

    fake = FakeGoogle()
    monkeypatch.setattr(google.httpx2, "post", fake.post)
    monkeypatch.setattr(google._public_keys, "get_signing_key_from_jwt", lambda token: FakeKey)
    return fake


def start_login(client: TestClient, fake_google: FakeGoogle) -> str:
    """按下登入按鈕，回傳 state。"""
    response = client.get("/api/auth/google/login")
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["location"]).query)
    fake_google.nonce = query["nonce"][0]
    return query["state"][0]


def finish_login(client: TestClient, state: str) -> str:
    """Google 轉回來，回傳接下來要去的網址。"""
    response = client.get("/api/auth/google/callback", params={"code": "abc", "state": state})
    assert response.status_code == 302
    return response.headers["location"]


def test_login_shows_name(client: TestClient, fake_google: FakeGoogle) -> None:
    location = finish_login(client, start_login(client, fake_google))
    assert location == "https://testserver"

    access_token = client.post("/api/auth/refresh").json()["access_token"]
    me = client.get("/api/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me.json()["display_name"] == "小明"


def test_refresh_cookie_is_protected(client: TestClient, fake_google: FakeGoogle) -> None:
    state = start_login(client, fake_google)
    response = client.get("/api/auth/google/callback", params={"code": "abc", "state": state})

    cookies = response.headers.get_list("set-cookie")
    cookie = next(c for c in cookies if c.startswith("refresh_token=")).lower()
    for attribute in ("httponly", "secure", "samesite=strict", "path=/api/auth"):
        assert attribute in cookie


def test_same_google_account_is_same_user(
    client: TestClient, fake_google: FakeGoogle, db: Session
) -> None:
    finish_login(client, start_login(client, fake_google))
    finish_login(client, start_login(client, fake_google))
    assert db.scalar(select(func.count()).select_from(User)) == 1


def test_only_hash_is_stored(client: TestClient, fake_google: FakeGoogle, db: Session) -> None:
    finish_login(client, start_login(client, fake_google))
    assert db.scalars(select(RefreshToken.token_hash)).one() != client.cookies["refresh_token"]


def test_cancelled_at_google(client: TestClient) -> None:
    response = client.get("/api/auth/google/callback", params={"error": "access_denied"})
    assert response.headers["location"] == "https://testserver/?login_error=cancelled"


def test_wrong_state_is_rejected(client: TestClient, fake_google: FakeGoogle) -> None:
    start_login(client, fake_google)
    assert finish_login(client, "wrong").endswith("login_error=failed")
    assert "refresh_token" not in client.cookies


def test_callback_without_starting_login_is_rejected(client: TestClient) -> None:
    assert finish_login(client, "any").endswith("login_error=failed")


@pytest.mark.parametrize(
    "bad_claims",
    [
        {"aud": "another-website"},
        {"iss": "https://evil.example"},
        {"exp": 1},
        {"nonce": "another-login"},
    ],
)
def test_bad_id_token_is_rejected(
    client: TestClient, fake_google: FakeGoogle, bad_claims: dict
) -> None:
    fake_google.claims |= bad_claims
    assert finish_login(client, start_login(client, fake_google)).endswith("login_error=failed")


def test_id_token_not_signed_by_google_is_rejected(
    client: TestClient, fake_google: FakeGoogle
) -> None:
    fake_google.signing_key = other_key
    assert finish_login(client, start_login(client, fake_google)).endswith("login_error=failed")
