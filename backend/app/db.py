from collections.abc import Iterator

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# engine 管理一組可以重複使用的資料庫連線（connection pool）。
# connect_timeout：3 秒連不上就放棄，不要讓請求一直等。
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 3},
)
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    """所有資料表的共同父類別。Alembic 從這裡知道有哪些表。"""

    # 統一限制（constraint）的名字，之後的 Migration 才能用名字修改它們。
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def get_db() -> Iterator[Session]:
    """每個請求拿到一個 session，請求結束後自動歸還連線。"""
    with SessionLocal() as db:
        yield db
