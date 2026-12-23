from logging.config import fileConfig

from alembic import context

# 匯入每個模組的 models，Alembic 才知道有哪些資料表。新增模組時要加在這裡。
import app.modules.identity.models  # noqa: F401
from app.db import Base, engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
