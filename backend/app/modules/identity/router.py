import logging
import secrets
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.modules.identity import google, service, tokens
from app.modules.identity.dependencies import CurrentUserId

logger = logging.getLogger(__name__)
router = APIRouter()

Db = Annotated[Session, Depends(get_db)]

REFRESH_COOKIE = "refresh_token"
LOGIN_FLOW_COOKIE = "login_flow"
# 只有登入相關的 API 會收到這些 cookie。
COOKIE_PATH = "/api/auth"


class AccessTokenOut(BaseModel):
    access_token: str


class MeOut(BaseModel):
    id: int
    display_name: str


@router.get("/auth/google/login")
def google_login() -> RedirectResponse:
    """登入第一步：把瀏覽器轉到 Google。"""
    state, nonce, code_verifier = (tokens.new_random_token() for _ in range(3))
    response = RedirectResponse(
        google.authorize_url(state, nonce, code_verifier), status.HTTP_302_FOUND
    )
    response.set_cookie(
        LOGIN_FLOW_COOKIE,
        tokens.create_login_flow_token(state, nonce, code_verifier),
        max_age=int(tokens.LOGIN_FLOW_LIFETIME.total_seconds()),
        path=COOKIE_PATH,
        httponly=True,
        secure=True,
        # 從 Google 轉回來算跨網站，用 strict 的話瀏覽器不會帶上這個 cookie。
        samesite="lax",
    )
    return response


@router.get("/auth/google/callback")
def google_callback(
    db: Db,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    login_flow: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """登入第二步：Google 把瀏覽器轉回來，帶著一次性的授權碼。"""
    if error == "access_denied":
        return _login_failed("cancelled")

    # state 要和第一步存的一樣，確認這次登入是從這個瀏覽器開始的。
    flow = tokens.read_login_flow_token(login_flow) if login_flow else None
    if not (flow and code and state and secrets.compare_digest(flow["state"], state)):
        return _login_failed("failed")

    try:
        google_user = google.fetch_user(code, flow["code_verifier"], flow["nonce"])
    except google.GoogleLoginError:
        logger.exception("Google 登入失敗")
        return _login_failed("failed")

    # 到這裡才開始用資料庫，等待 Google 時不會占用連線。
    user_id = service.find_or_create_user(db, "google", google_user.sub, google_user.name)
    login = service.issue_tokens(db, user_id)
    db.commit()

    # Access Token 不放在網址，網頁載入後會用 cookie 來換。
    response = RedirectResponse(settings.public_url, status.HTTP_302_FOUND)
    response.delete_cookie(LOGIN_FLOW_COOKIE, path=COOKIE_PATH)
    _set_refresh_cookie(response, login.refresh_token)
    return response


@router.post("/auth/refresh", response_model=AccessTokenOut)
def refresh(db: Db, response: Response, refresh_token: Annotated[str | None, Cookie()] = None):
    """用 cookie 裡的 refresh token 換新的 access token。"""
    login = service.refresh_login(db, refresh_token) if refresh_token else None
    # 失敗時也要 commit，否則「撤銷所有 token」會跟著消失。
    db.commit()

    if login is None:
        failed = JSONResponse({"detail": "請先登入"}, status.HTTP_401_UNAUTHORIZED)
        _delete_refresh_cookie(failed)
        return failed

    _set_refresh_cookie(response, login.refresh_token)
    response.headers["Cache-Control"] = "no-store"
    return AccessTokenOut(access_token=login.access_token)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    db: Db, response: Response, refresh_token: Annotated[str | None, Cookie()] = None
) -> None:
    if refresh_token:
        service.logout(db, refresh_token)
        db.commit()
    _delete_refresh_cookie(response)


@router.get("/me")
def me(db: Db, user_id: CurrentUserId) -> MeOut:
    user = service.get_user(db, user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="請先登入")
    return MeOut(id=user.id, display_name=user.display_name)


def _login_failed(reason: str) -> RedirectResponse:
    response = RedirectResponse(
        f"{settings.public_url}/?login_error={reason}", status.HTTP_302_FOUND
    )
    response.delete_cookie(LOGIN_FLOW_COOKIE, path=COOKIE_PATH)
    return response


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        max_age=int(tokens.REFRESH_TOKEN_LIFETIME.total_seconds()),
        path=COOKIE_PATH,
        httponly=True,  # JS 讀不到
        secure=True,  # 只走 HTTPS（localhost 例外）
        samesite="strict",  # 別的網站發出的請求不會帶上
    )


def _delete_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        REFRESH_COOKIE, path=COOKIE_PATH, httponly=True, secure=True, samesite="strict"
    )
