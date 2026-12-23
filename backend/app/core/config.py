from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: SecretStr
    secret_key: SecretStr
    environment: str = "development"
    upload_dir: Path = BACKEND_DIR / "armazenamento"
    upload_max_bytes: int = 5 * 1024 * 1024
    upload_max_arquivos: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()