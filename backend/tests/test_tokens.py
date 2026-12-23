from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.modules.identity import tokens


def test_access_token_round_trip() -> None:
    assert tokens.read_access_token(tokens.create_access_token(7)) == 7


def test_expired_access_token_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tokens, "ACCESS_TOKEN_LIFETIME", timedelta(seconds=-1))
    assert tokens.read_access_token(tokens.create_access_token(7)) is None


def test_login_flow_token_is_not_an_access_token() -> None:
    assert tokens.read_access_token(tokens.create_login_flow_token("s", "n", "v")) is None


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer nonsense"}])
def test_me_requires_login(client: TestClient, headers: dict) -> None:
    assert client.get("/api/me", headers=headers).status_code == 401
