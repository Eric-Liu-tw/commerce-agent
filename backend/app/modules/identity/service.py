"""登入的業務規則。這裡的函式都不 commit，由 router 在最後一起 commit。"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.identity import tokens
from app.modules.identity.models import RefreshToken, User, UserIdentity

logger = logging.getLogger(__name__)


@dataclass
class LoginTokens:
    access_token: str
    refresh_token: str


def find_or_create_user(db: Session, provider: str, provider_user_id: str, name: str) -> int:
    """第一次登入時建立使用者，之後都回傳同一個 user_id。"""
    find = select(UserIdentity.user_id).where(
        UserIdentity.provider == provider,
        UserIdentity.provider_user_id == provider_user_id,
    )
    user_id = db.scalar(find)
    if user_id is not None:
        return user_id

    try:
        # savepoint：失敗時只取消這一小段，不影響整個 transaction。
        with db.begin_nested():
            user = User(display_name=name)
            db.add(user)
            db.flush()  # 送出 INSERT，取得資料庫產生的 user.id
            db.add(
                UserIdentity(user_id=user.id, provider=provider, provider_user_id=provider_user_id)
            )
        return user.id
    except IntegrityError:
        # 同一個人同時登入兩次，另一個請求先建立好了。
        return db.scalars(find).one()


def issue_tokens(db: Session, user_id: int) -> LoginTokens:
    refresh_token = tokens.new_random_token()
    db.add(
        RefreshToken(
            user_id=user_id,
            token_hash=tokens.hash_token(refresh_token),
            expires_at=datetime.now(UTC) + tokens.REFRESH_TOKEN_LIFETIME,
        )
    )
    db.flush()
    return LoginTokens(tokens.create_access_token(user_id), refresh_token)


def consume_refresh_token(db: Session, token_hash: str) -> int | None:
    """把還能用的 refresh token 標成用過（填上 used_at）。

    成功時回傳 user_id。token 不存在、過期、用過或已作廢時回傳 None。
    兩個請求同時拿同一個 token 來，只能有一個成功。
    """
    # TODO（練習）：用 SQLAlchemy 的 update() 完成。
    raise NotImplementedError


def refresh_login(db: Session, refresh_token: str) -> LoginTokens | None:
    """用舊的 refresh token 換一組新的。不能換時回傳 None，使用者要重新登入。"""
    token_hash = tokens.hash_token(refresh_token)

    user_id = consume_refresh_token(db, token_hash)
    if user_id is not None:
        return issue_tokens(db, user_id)

    # 不能用的原因有好幾種，這裡只處理「用過的 token 又出現」。
    # 已作廢的不算，否則舊裝置每次打開網頁，都會把重新登入的裝置再登出一次。
    reused = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.used_at.is_not(None),
            RefreshToken.revoked_at.is_(None),
        )
    )
    if reused is None:
        return None

    # 使用者換發到一半就重新整理，瀏覽器會收不到新的 token，只能再送一次舊的。
    if datetime.now(UTC) - reused.used_at < tokens.REFRESH_REUSE_GRACE:
        return issue_tokens(db, reused.user_id)

    logger.warning("用過的 refresh token 再次出現，可能被偷。user_id=%s", reused.user_id)
    revoke_all_refresh_tokens(db, reused.user_id)
    return None


def revoke_all_refresh_tokens(db: Session, user_id: int) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=func.now())
    )


def logout(db: Session, refresh_token: str) -> None:
    """只登出這個瀏覽器，其他裝置不受影響。"""
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == tokens.hash_token(refresh_token),
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=func.now())
    )


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)
