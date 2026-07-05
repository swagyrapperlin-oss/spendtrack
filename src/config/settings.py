import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class AppSettings(BaseSettings):
    APP_ENV: str = Field(default="production")
    TELEGRAM_BOT_TOKEN: str
    WEBHOOK_URL: str
    DATABASE_URL: str
    REDIS_URL: str
    AI_CONFIDENCE_THRESHOLD: float = 0.80
    ENCRYPTION_KEY: str

    model_config = SettingsConfigDict(
        env_file=".env" if os.path.exists(".env") else None,
        extra="ignore"
    )

settings = AppSettings()