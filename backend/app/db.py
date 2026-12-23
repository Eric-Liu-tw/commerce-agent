from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

# engine 管理一組可以重複使用的資料庫連線（connection pool）。
# connect_timeout：3 秒連不上就放棄，不要讓請求一直等。
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 3},
)
SessionLocal = sessionmaker(engine)


def get_db() -> Iterator[Session]:
    """每個請求拿到一個 session，請求結束後自動歸還連線。"""
    with SessionLocal() as db:
        yield db
