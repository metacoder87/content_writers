from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Local Article Studio"
    api_v1_prefix: str = "/api"
    frontend_origin: str = "http://localhost:5173"
    log_level: str = "INFO"

    database_url: str = Field(
        default_factory=lambda: f"sqlite:///{(BACKEND_DIR / 'data' / 'articles.db').as_posix()}"
    )
    crewai_storage_dir: str = Field(
        default_factory=lambda: str(BACKEND_DIR / ".cache" / "crewai")
    )

    llm_provider: str = "ollama"
    llm_base_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5:32b"
    llm_api_key: str = "local"
    llm_temperature: float = 0.2
    request_timeout_seconds: int = 20

    search_results_limit: int = 5
    search_page_fetch_limit: int = 3

    crewai_verbose: bool = False
    crewai_tracing_enabled: bool = False
    crewai_disable_telemetry: bool = True

    @field_validator(
        "frontend_origin",
        "database_url",
        "crewai_storage_dir",
        "llm_base_url",
        "llm_model",
        "llm_api_key",
        mode="before",
    )
    @classmethod
    def strip_string_values(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("llm_provider", mode="before")
    @classmethod
    def normalize_provider(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().lower().replace("-", "_")
        return value

    @property
    def cors_origins(self) -> list[str]:
        return [self.frontend_origin]

    @property
    def resolved_llm_model(self) -> str:
        if "/" in self.llm_model:
            return self.llm_model

        provider_prefix = {
            "ollama": "ollama",
            "lm_studio": "openai",
            "openai_compatible": "openai",
        }.get(self.llm_provider, self.llm_provider)
        return f"{provider_prefix}/{self.llm_model}"

    @property
    def sqlite_path(self) -> Path:
        if not self.database_url.startswith("sqlite:///"):
            raise ValueError("Only sqlite:/// URLs are supported in this local app.")
        return Path(self.database_url.removeprefix("sqlite:///"))

    def ensure_directories(self) -> None:
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        Path(self.crewai_storage_dir).mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
