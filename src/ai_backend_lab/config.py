from functools import lru_cache
from typing import Literal, Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

OrderCommandBackend = Literal["local", "grpc"]


class Settings(BaseSettings):
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str

    # Risk service configuration
    risk_service_base_url: str
    risk_connect_timeout: float = 2.0
    risk_read_timeout: float = 5.0
    risk_write_timeout: float = 5.0
    risk_pool_timeout: float = 2.0
    risk_max_attempts: int = 3
    risk_retry_initial_wait: float = 0.2
    risk_retry_max_wait: float = 2.0

    # Order command gateway configuration
    order_command_backend: OrderCommandBackend = "local"
    order_command_grpc_target: str | None = None
    order_command_timeout_seconds: float = 3.0

    # LLM configuration
    openai_api_key: SecretStr
    llm_model: str
    llm_timeout_seconds: float = 60.0
    llm_max_output_tokens: int = 1000
    llm_max_attempts: int = 2
    llm_retry_initial_wait: float = 0.5
    llm_retry_max_wait: float = 4.0
    agent_max_steps: int = 6

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @model_validator(mode="after")
    def _require_grpc_target(self) -> Self:
        if self.order_command_backend == "grpc" and not self.order_command_grpc_target:
            raise ValueError(
                "ORDER_COMMAND_GRPC_TARGET is required "
                "when ORDER_COMMAND_BACKEND=grpc"
            )
        return self


@lru_cache
def load_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]
