from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    postgres_db: str = Field(alias="POSTGRES_DB")
    postgres_user: str = Field(alias="POSTGRES_USER")
    postgres_password: str = Field(alias="POSTGRES_PASSWORD")
    postgres_host: str = Field(default="127.0.0.1", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_ssl: bool = Field(default=False, alias="POSTGRES_SSL")

    app_name: str = Field(default="DDP Sensitive Data Discovery", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    api_host: str = Field(default="127.0.0.1", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    ddp_secret_key: str = Field(default="", alias="DDP_SECRET_KEY")

    max_file_size_mb: int = Field(default=25, alias="MAX_FILE_SIZE_MB")
    max_extract_seconds: int = Field(default=30, alias="MAX_EXTRACT_SECONDS")
    scan_concurrency: int = Field(default=2, alias="SCAN_CONCURRENCY")
    follow_symlinks: bool = Field(default=False, alias="FOLLOW_SYMLINKS")
    temp_dir: str = Field(default=".ddp_tmp", alias="TEMP_DIR")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def database_url(self) -> str:
        sslmode = "require" if self.postgres_ssl else "disable"
        user = quote_plus(self.postgres_user)
        password = quote_plus(self.postgres_password)
        return (
            f"postgresql+psycopg2://{user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
            f"?sslmode={sslmode}"
        )

    @property
    def is_development(self) -> bool:
        return self.app_env.lower() in {"development", "dev", "local"}

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def temp_path(self) -> Path:
        path = Path(self.temp_dir)
        if not path.is_absolute():
            path = ROOT_DIR / path
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
