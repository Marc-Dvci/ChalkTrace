from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="CHALKTRACE_", extra="ignore")

    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = Field(default=7777, ge=1, le=65535)
    log_level: str = "INFO"
    database_path: Path = Path(".chalktrace/chalktrace.db")
    signing_key_path: Path = Path(".chalktrace/product-signing-key.pem")
    session_ttl_hours: int = Field(default=24, ge=1, le=24 * 30)
    upload_max_bytes: int = Field(default=25 * 1024 * 1024, ge=1024, le=100 * 1024 * 1024)
    openai_api_key: str | None = Field(default=None, validation_alias="OPENAI_API_KEY")
    openai_architect_model: str = "gpt-5.6-sol"
    openai_builder_model: str = "gpt-5.6-terra"
    openai_label_model: str = "gpt-5.6-luna"
    openai_timeout_seconds: float = Field(default=60.0, ge=1, le=300)
    live_build_enabled: bool = False
    live_build_token: str | None = None
    max_demo_sessions: int = Field(default=512, ge=8, le=10000)
    mcp_enabled: bool = False
    mcp_token: str | None = None
    local_openai_base_url: str = "http://127.0.0.1:5000/v1"
    local_openai_api_key: str = "chalktrace-local"
    local_low_resource_model_id: str = "local/gemma-4-e4b-it-iq4-xs"
    local_low_resource_model_path: Path = Path("models/gemma-4-E4B-it-IQ4_XS.gguf")
    local_model_verify_digest: bool = False
    local_model_timeout_seconds: float = Field(default=120.0, ge=1, le=900)
    local_inference_engine: str = "text-generation-webui"
    local_inference_runtime_version: str = "user-managed"
    local_hardware_class: str = "edge-8gb"


@lru_cache
def get_settings() -> Settings:
    return Settings()
