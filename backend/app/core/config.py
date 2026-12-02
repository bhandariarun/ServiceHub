from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str
    jwt_secret: SecretStr = Field(min_length=32)
    token_minutes: int = Field(default=60, gt=0)
    refresh_token_days: int = Field(default=14, gt=0)
    frontend_origin: str = "http://localhost:5173"
    admin_email: str = ""
    admin_password: SecretStr = SecretStr("")


@lru_cache
def settings() -> Settings:
    return Settings()
