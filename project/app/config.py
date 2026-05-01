from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    environment: str = "dev"
    testing: bool = False

    secret_key: str = "dev-secret-key"

    database_url: str = ""
    database_test_url: str = ""
    legacy_database_url: str = ""

    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None

    allowed_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    access_token_expire_minutes: int = 60

    admin_email: str = "admin@smartwarehouse.dev"
    admin_password: str = "Admin1234!"

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (json.JSONDecodeError, ValueError):
                return [o.strip() for o in v.split(",")]
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="allow",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
