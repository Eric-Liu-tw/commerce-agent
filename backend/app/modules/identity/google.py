"""和 Google 溝通。這個檔案不碰我們的資料庫。"""

import base64
import hashlib
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx2
import jwt

from app.config import settings

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
ISSUERS = ["https://accounts.google.com", "accounts.google.com"]

# Google 用私鑰簽 ID Token，我們用它公開的公鑰驗證。公鑰會快取，不用每次下載。
_public_keys = jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs", timeout=5)


class GoogleLoginError(Exception):
    """Google 登入失敗：連不上、授權碼無效，或 ID Token 驗證不過。"""


@dataclass
class GoogleUser:
    sub: str
    name: str


def redirect_uri() -> str:
    # 必須和 Google Cloud Console 裡填的一模一樣。
    return f"{settings.public_url}/api/auth/google/callback"


def authorize_url(state: str, nonce: str, code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode()).digest()
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": "openid profile",  # 用不到 email，所以不要求
        "state": state,
        "nonce": nonce,
        "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"=").decode(),
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    return f"{AUTHORIZE_URL}?{urlencode(params)}"


def fetch_user(code: str, code_verifier: str, nonce: str) -> GoogleUser:
    """用一次性的授權碼換 ID Token，驗證後回傳使用者資料。"""
    try:
        response = httpx2.post(
            TOKEN_URL,
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "code": code,
                "code_verifier": code_verifier,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri(),
            },
            timeout=10,
        )
        response.raise_for_status()
        id_token = response.json()["id_token"]
    except (httpx2.HTTPError, ValueError, KeyError) as error:
        raise GoogleLoginError("無法用授權碼換到 ID Token") from error
    return verify_id_token(id_token, nonce)


def verify_id_token(id_token: str, nonce: str) -> GoogleUser:
    try:
        key = _public_keys.get_signing_key_from_jwt(id_token).key
        claims = jwt.decode(
            id_token,
            key,
            algorithms=["RS256"],
            audience=settings.google_client_id,  # 是發給我們的，不是發給別的網站的
            issuer=ISSUERS,
            options={"require": ["exp", "aud", "iss", "sub"]},
            leeway=10,  # 容許兩邊時鐘差 10 秒
        )
    except jwt.PyJWTError as error:
        raise GoogleLoginError("ID Token 驗證失敗") from error

    if claims.get("nonce") != nonce:
        raise GoogleLoginError("ID Token 不屬於這次登入")
    return GoogleUser(sub=claims["sub"], name=claims.get("name") or "使用者")
