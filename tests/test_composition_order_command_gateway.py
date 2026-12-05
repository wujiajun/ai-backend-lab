import grpc
import pytest
from sqlalchemy.orm import sessionmaker

from ai_backend_lab.application.services import OrderService
from ai_backend_lab.composition import (
    build_order_command_gateway,
    build_order_service,
)
from ai_backend_lab.infrastructure.order_commands.grpc import (
    GrpcOrderCommandGateway,
)
from ai_backend_lab.infrastructure.order_commands.local import (
    LocalOrderCommandGateway,
)
from tests.fakes.risk import FakeRiskGateway


def _order_service() -> OrderService:
    # Construction only: no session is opened, so no database is needed.
    return build_order_service(
        session_factory=sessionmaker(),
        risk_gateway=FakeRiskGateway(),
    )


def test_local_backend_builds_local_gateway() -> None:
    gateway = build_order_command_gateway(
        backend="local",
        order_service=_order_service(),
        grpc_channel=None,
        timeout_seconds=3.0,
    )

    assert isinstance(gateway, LocalOrderCommandGateway)


@pytest.mark.asyncio
async def test_grpc_backend_builds_grpc_gateway() -> None:
    async with grpc.aio.insecure_channel("127.0.0.1:50051") as channel:
        gateway = build_order_command_gateway(
            backend="grpc",
            order_service=_order_service(),
            grpc_channel=channel,
            timeout_seconds=3.0,
        )

    assert isinstance(gateway, GrpcOrderCommandGateway)


def test_grpc_backend_without_channel_fails_fast() -> None:
    with pytest.raises(RuntimeError, match="no gRPC channel"):
        build_order_command_gateway(
            backend="grpc",
            order_service=_order_service(),
            grpc_channel=None,
            timeout_seconds=3.0,
        )
