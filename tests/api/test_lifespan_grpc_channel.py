import grpc
import pytest
from fastapi.testclient import TestClient

from ai_backend_lab.api import app as app_module
from ai_backend_lab.config import Settings


def _settings(**overrides: object) -> Settings:
    base: dict[str, object] = {
        "database_url": "mysql+pymysql://u:p@127.0.0.1:3306/db",
        "risk_service_base_url": "http://127.0.0.1:9001",
        "openai_api_key": "test-key",
        "llm_model": "test-model",
    }
    return Settings(_env_file=None, **{**base, **overrides})  # type: ignore[arg-type]


def test_local_backend_does_not_create_grpc_channel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(app_module, "load_settings", lambda: _settings())

    with TestClient(app_module.app):
        assert app_module.app.state.order_command_grpc_channel is None


def test_grpc_backend_creates_and_closes_channel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        app_module,
        "load_settings",
        lambda: _settings(
            order_command_backend="grpc",
            order_command_grpc_target="127.0.0.1:50051",
        ),
    )

    with TestClient(app_module.app):
        channel = app_module.app.state.order_command_grpc_channel
        assert channel is not None
        assert channel.get_state() != grpc.ChannelConnectivity.SHUTDOWN

    assert channel.get_state() == grpc.ChannelConnectivity.SHUTDOWN
