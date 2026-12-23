from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """從環境變數讀取設定，開發時也會讀 backend/.env。"""

    model_config = SettingsConfigDict(env_file=".env")

    database_url: str


settings = Settings()
