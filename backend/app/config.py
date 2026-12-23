from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """從環境變數讀取設定，開發時也會讀 backend/.env。"""

    model_config = SettingsConfigDict(env_file=".env")

    database_url: str

    # 使用者在瀏覽器看到的網址。Google 登入完會回到這裡。
    public_url: str = "http://localhost:3000"

    google_client_id: str = Field(min_length=1)
    google_client_secret: str = Field(min_length=1)

    # 用來簽發我們自己的 token。知道它的人可以假冒任何使用者。
    jwt_secret: str = Field(min_length=32)


settings = Settings()
