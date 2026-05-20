"""Strongly-typed application settings loaded from environment.

Django still reads its own settings from ``config.settings``; this module
provides a Pydantic-validated view of the environment for non-Django code
(auth providers, GraphQL context, etc.).
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


AppEnv = Literal["local", "production"]
AuthProvider = Literal["local", "supabase"]
ChannelLayer = Literal["memory", "redis"]


class AppSettings(BaseSettings):
    """Validated runtime configuration."""

    model_config = SettingsConfigDict(
        env_file=None,  # manage.py already loaded the right .env file
        case_sensitive=False,
        extra="ignore",
    )

    app_env: AppEnv = "local"

    # Django
    django_secret_key: str = "dev-secret-key-not-for-production"
    django_debug: bool = True
    django_allowed_hosts: str = "localhost,127.0.0.1"

    # Database
    database_url: str = ""

    # CORS
    cors_allowed_origins: str = "http://localhost:3000"

    # Auth
    auth_provider: AuthProvider = "local"
    local_jwt_secret: str = "local-dev-secret-change-me"
    local_jwt_algorithm: str = "HS256"
    local_jwt_expiry_minutes: int = 1440

    # Supabase
    supabase_url: str = ""
    supabase_jwt_audience: str = "authenticated"
    supabase_service_role_key: str = ""
    supabase_anon_key: str = ""

    # Realtime
    enable_realtime: bool = False
    channel_layer_backend: ChannelLayer = "memory"
    redis_url: str = ""

    # Misc
    frontend_url: str = "http://localhost:3000"

    @field_validator("auth_provider")
    @classmethod
    def _validate_supabase_settings(cls, value: AuthProvider, info) -> AuthProvider:  # type: ignore[no-untyped-def]
        return value

    @property
    def allowed_hosts_list(self) -> list[str]:
        return [h.strip() for h in self.django_allowed_hosts.split(",") if h.strip()]

    @property
    def cors_allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    return AppSettings()  # type: ignore[call-arg]
