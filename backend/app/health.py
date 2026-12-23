import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


def check_database(db: Session) -> bool:
    """資料庫能正常回應時回傳 True，否則回傳 False。"""
    try:
        db.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        logger.exception("資料庫檢查失敗")
        return False


@router.get("/health")
def health(db: Annotated[Session, Depends(get_db)], response: Response) -> dict[str, str]:
    if check_database(db):
        return {"status": "ok", "database": "ok"}

    # 503 = 服務暫時無法使用
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "error", "database": "unavailable"}
