from pydantic_settings import BaseSettings
from pydantic import field_validator
from pathlib import Path


class Settings(BaseSettings):
    BOT_TOKEN: str
    ADMIN_USER_ID: int
    TIMEZONE: str = "Asia/Almaty"
    NEWS_TIME: str = "08:30"
    LEETCODE_TIME: str = "19:00"
    GO_TEST_TIME: str = "20:00"
    DB_PATH: str = "data/bot.db"
    NEWS_API_KEY: str = ""

    @field_validator("DB_PATH")
    @classmethod
    def ensure_db_dir(cls, v: str) -> str:
        Path(v).parent.mkdir(parents=True, exist_ok=True)
        return v

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
