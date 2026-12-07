from functools import lru_cache

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://creator_os_app:creator_os_app_dev_only@localhost:5432/creator_os"
    migration_database_url: str = "postgresql://creator_os_owner:creator_os_owner_dev_only@localhost:5432/creator_os"
    redis_url: str = "redis://localhost:6379/0"
    frontend_origins: str = "http://localhost:3000"
    session_ttl_hours: int = 168
    cookie_secure: bool = False
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-6.1-terra"
    ai_daily_generation_limit: int = 10
    ai_user_daily_generation_limit: int = 20
    ai_max_output_tokens: int = 2200

    @model_validator(mode="after")
    def validate_runtime_security(self):
        if self.session_ttl_hours < 1 or self.session_ttl_hours > 720:
            raise ValueError("SESSION_TTL_HOURS must be between 1 and 720.")
        if self.is_production and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be true in production.")
        if self.ai_daily_generation_limit < 1 or self.ai_daily_generation_limit > 1000:
            raise ValueError("AI_DAILY_GENERATION_LIMIT must be between 1 and 1000.")
        if self.ai_user_daily_generation_limit < 1 or self.ai_user_daily_generation_limit > 2000:
            raise ValueError("AI_USER_DAILY_GENERATION_LIMIT must be between 1 and 2000.")
        if self.ai_max_output_tokens < 300 or self.ai_max_output_tokens > 8000:
            raise ValueError("AI_MAX_OUTPUT_TOKENS must be between 300 and 8000.")
        if not self.openai_model.strip() or len(self.openai_model) > 120:
            raise ValueError("OPENAI_MODEL must be a non-empty model identifier.")
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
