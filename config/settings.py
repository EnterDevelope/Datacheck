"""Application configuration management."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration derived from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    environment: Literal["development",
                         "staging", "production"] = "development"

    # LLM provider selection
    # - "azure_openai": Azure AI Foundry(Azure OpenAI) 배포 기반
    # - "openai": OpenAI API 기반
    llm_provider: Literal["azure_openai", "openai"] = Field(
        default="azure_openai",
        validation_alias="LLM_PROVIDER",
    )

    # OpenAI / LangChain
    openai_api_key: Optional[SecretStr] = Field(
        default=None, validation_alias="OPENAI_API_KEY"
    )
    openai_model: str = Field(default="gpt-4o-mini",
                              validation_alias="OPENAI_MODEL")
    langchain_tracing_v2: bool = Field(
        default=False, validation_alias="LANGCHAIN_TRACING_V2"
    )
    langchain_endpoint: Optional[HttpUrl] = Field(
        default=None, validation_alias="LANGCHAIN_ENDPOINT"
    )

    # Azure OpenAI (Azure AI Foundry)
    azure_openai_endpoint: Optional[HttpUrl] = Field(
        default=None, validation_alias="AZURE_OPENAI_ENDPOINT"
    )
    azure_openai_api_key: Optional[SecretStr] = Field(
        default=None, validation_alias="AZURE_OPENAI_API_KEY"
    )
    azure_openai_api_version: Optional[str] = Field(
        default=None, validation_alias="AZURE_OPENAI_API_VERSION"
    )
    azure_openai_chat_deployment: Optional[str] = Field(
        default=None, validation_alias="AZURE_OPENAI_CHAT_DEPLOYMENT"
    )

    # Google OAuth
    google_client_id: str = Field(validation_alias="GOOGLE_CLIENT_ID")
    google_client_secret: SecretStr = Field(
        validation_alias="GOOGLE_CLIENT_SECRET")
    # NOTE: redirect_uri는 Google Cloud Console에 등록된 값과 "문자열이 완전히 동일"해야 합니다.
    # HttpUrl 타입을 쓰면 "http://localhost:8501" 같은 값이 "http://localhost:8501/"로 정규화되어
    # redirect_uri_mismatch를 유발할 수 있어 문자열로 유지합니다.
    google_redirect_uri: str = Field(
        default="http://localhost:8501",
        validation_alias="GOOGLE_REDIRECT_URI",
    )
    # If set, restrict login to a single email domain (e.g. "company.com" or "@company.com").
    # If unset, allow any Google account to sign in.
    allowed_domain: Optional[str] = Field(default=None, validation_alias="ALLOWED_DOMAIN")

    # File handling / Agent defaults
    max_upload_mb: int = Field(default=500, validation_alias="MAX_UPLOAD_MB")
    agent_max_retries: int = Field(
        default=3, validation_alias="AGENT_MAX_RETRIES")
    cache_ttl_minutes: int = Field(
        default=30, validation_alias="CACHE_TTL_MINUTES")
    # LangChain pandas agent는 python repl tool(opt-in)이 필요합니다.
    # - development: 기본 True (로컬 분석/시각화 기능 동작)
    # - staging/production: 기본 False (명시적으로 env로 opt-in 필요)
    agent_allow_dangerous_code: bool = Field(
        default=False,
        validation_alias="AGENT_ALLOW_DANGEROUS_CODE",
    )

    @property
    def effective_agent_allow_dangerous_code(self) -> bool:
        if self.environment == "development":
            return True
        return self.agent_allow_dangerous_code

    # Logging
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return memoized settings."""
    return Settings()  # type: ignore[call-arg]
