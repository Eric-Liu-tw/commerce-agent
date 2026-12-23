"""產生和驗證 token。這個檔案不碰資料庫。"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt

from app.config import settings

ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)
REFRESH_TOKEN_LIFETIME = timedelta(days=14)
# 剛用過的 refresh token 在這段時間內再出現，不當成被偷。
REFRESH_REUSE_GRACE = timedelta(seconds=10)
LOGIN_FLOW_LIFETIME = timedelta(minutes=10)

ALGORITHM = "HS256"


def _encode(audience: str, lifetime: timedelta, claims: dict[str, str]) -> str:
    now = datetime.now(UTC)
    payload = {**claims, "aud": audience, "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def _decode(audience: str, token: str) -> dict[str, str] | None:
    try:
        return jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[ALGORITHM],
            audience=audience,
            options={"require": ["exp", "aud"]},
        )
    except jwt.InvalidTokenError:
        return None


# aud（audience）寫明 token 的用途，避免拿登入流程的 token 來呼叫 API。
def create_access_token(user_id: int) -> str:
    return _encode("access", ACCESS_TOKEN_LIFETIME, {"sub": str(user_id)})


def read_access_token(token: str) -> int | None:
    """有效時回傳 user_id，無效或過期時回傳 None。"""
    claims = _decode("access", token)
    return int(claims["sub"]) if claims else None


def create_login_flow_token(state: str, nonce: str, code_verifier: str) -> str:
    claims = {"state": state, "nonce": nonce, "code_verifier": code_verifier}
    return _encode("login-flow", LOGIN_FLOW_LIFETIME, claims)


def read_login_flow_token(token: str) -> dict[str, str] | None:
    return _decode("login-flow", token)


def new_random_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    # token 是 256 bit 的亂數，猜不到，所以不需要密碼用的慢速 hash（例如 bcrypt）。
    return hashlib.sha256(token.encode()).hexdigest()
