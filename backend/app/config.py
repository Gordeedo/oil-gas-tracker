"""
Application settings, loaded from the .env file at the project root
(oil-gas-tracker/.env) regardless of which directory you run uvicorn from.
"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> backend/app -> backend -> oil-gas-tracker (project root)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ENV_FILE_PATH = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    alpha_vantage_api_key: str = "your_alpha_vantage_key_here"
    newsapi_key: str = "your_newsapi_key_here"
    sec_edgar_user_agent: str = "Your Name your.email@example.com"

    database_url: str = (
        "postgresql://oiltracker:oiltracker_dev_password@localhost:5432/oil_gas_tracker"
    )

    backend_cors_origins: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",")]


settings = Settings()
