from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db import get_db

router = APIRouter()


def check_database(db: Session) -> bool:
    """資料庫能正常回應時回傳 True，否則回傳 False。"""
    # TODO（第 1 題）：選出正確的寫法，取代下面這一行。
    return False


@router.get("/health")
def health(db: Annotated[Session, Depends(get_db)], response: Response) -> dict[str, str]:
    if check_database(db):
        return {"status": "ok", "database": "ok"}

    # 503 = 服務暫時無法使用
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "error", "database": "unavailable"}
