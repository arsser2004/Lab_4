"""Загрузка настроек приложения из переменных окружения (.env)."""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Параметры БД, JWT, OAuth, cookies, сброса пароля и OpenAPI."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"

    db_user: str = "student"
    db_password: str = "Password"
    db_name: str = "wp_labs"
    db_host: str = "localhost"
    db_port: int = 5432
    port: int = 4200

    api_title: str = "Days Before New Year API"
    api_version: str = "4.0.0"
    api_description: str = (
        "REST API лабораторных работ №1–№4. "
        "Lab_2: CRUD /events. Lab_3: JWT в HttpOnly cookies, OAuth Yandex. "
        "Lab_4: OpenAPI документация (Code-First)."
    )

    jwt_access_secret: str = "change_me_access_secret_in_production"
    jwt_refresh_secret: str = "change_me_refresh_secret_in_production"
    jwt_access_expiration: str = "15m"
    jwt_refresh_expiration: str = "7d"

    oauth_provider: str = "yandex"
    client_id: str = ""
    client_secret: str = ""
    callback_url: str = "http://localhost:4200/auth/yandex/callback"
    oauth_success_redirect: str = "http://localhost:4200/api/docs"
    oauth_send_redirect_uri: bool = False

    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    password_reset_expiration: str = "1h"
    password_reset_expose_token: bool = False

    @field_validator("callback_url", "oauth_success_redirect")
    @classmethod
    def strip_url(cls, value: str) -> str:
        return value.strip().rstrip("/") if value else value

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in {"production", "prod"}

    @property
    def swagger_enabled(self) -> bool:
        return not self.is_production

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


settings = Settings()
