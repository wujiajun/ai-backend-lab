import pytest
from pydantic import ValidationError

from ai_backend_lab.config import Settings


def _settings(**overrides: object) -> Settings:
    base: dict[str, object] = {
        "database_url": "mysql+pymysql://u:p@127.0.0.1:3306/db",
        "risk_service_base_url": "http://127.0.0.1:9001",
        "openai_api_key": "test-key",
        "llm_model": "test-model",
    }
    return Settings(_env_file=None, **{**base, **overrides})  # type: ignore[arg-type]


def test_order_command_backend_defaults_to_local() -> None:
    settings = _settings()

    assert settings.order_command_backend == "local"
    assert settings.order_command_grpc_target is None


def test_grpc_backend_requires_target() -> None:
    with pytest.raises(ValidationError):
        _settings(order_command_backend="grpc")


def test_grpc_backend_accepts_target() -> None:
    settings = _settings(
        order_command_backend="grpc",
        order_command_grpc_target="127.0.0.1:50051",
    )

    assert settings.order_command_grpc_target == "127.0.0.1:50051"
