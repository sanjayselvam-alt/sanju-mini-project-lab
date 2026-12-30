from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://leadflow:local-dev-only@localhost:5432/leadflow_crm"
    jwt_secret: str = "development-only-change-this-secret-before-deploying-2026"
    jwt_issuer: str = "leadflow-crm"
    access_token_minutes: int = Field(default=30, ge=5, le=1440)
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/integrations/gmail/callback"
    gmail_token_encryption_key: str = ""

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def validate_for_runtime(self) -> None:
        if len(self.jwt_secret) < 32:
            raise RuntimeError("JWT_SECRET must contain at least 32 characters.")
        if self.app_env.lower() == "production":
            if (
                self.jwt_secret.startswith("development-only")
                or "local-dev" in self.jwt_secret
                or "change-this" in self.jwt_secret
                or "replace-with" in self.jwt_secret
            ):
                raise RuntimeError("A unique JWT_SECRET is required in production.")
            if "*" in self.allowed_origins:
                raise RuntimeError("Wildcard CORS origins are forbidden in production.")
            if not self.database_url.startswith("postgresql"):
                raise RuntimeError("Production must use PostgreSQL.")
            if self.google_client_secret and not self.gmail_token_encryption_key:
                raise RuntimeError("GMAIL_TOKEN_ENCRYPTION_KEY is required when Gmail OAuth is enabled.")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_for_runtime()
    return settings


settings = get_settings()
