import grpc
from sqlalchemy.orm import Session, sessionmaker

from ai_backend_lab.application.order_agent.executor import (
    ToolExecutor,
)
from ai_backend_lab.application.order_agent.registry import (
    ToolRegistry,
)
from ai_backend_lab.application.order_agent.run_service import (
    AgentRunService,
)
from ai_backend_lab.application.order_agent.service import (
    OrderAgentService,
)
from ai_backend_lab.application.order_agent.tools import (
    CancelOrderTool,
    GetOrderTool,
)
from ai_backend_lab.application.order_assistant.service import OrderAssistantService
from ai_backend_lab.application.ports.llm import LLMGateway
from ai_backend_lab.application.ports.order_commands import OrderCommandGateway
from ai_backend_lab.application.ports.risk import RiskGateway
from ai_backend_lab.application.services import OrderService
from ai_backend_lab.config import OrderCommandBackend
from ai_backend_lab.contracts.order.v1 import order_service_pb2_grpc
from ai_backend_lab.infrastructure.agent.run_store import (
    SqlAlchemyAgentRunStore,
)
from ai_backend_lab.infrastructure.agent.tool_execution_store import (
    SqlAlchemyToolExecutionStore,
)
from ai_backend_lab.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from ai_backend_lab.infrastructure.order_commands.grpc import (
    GrpcOrderCommandGateway,
)
from ai_backend_lab.infrastructure.order_commands.local import (
    LocalOrderCommandGateway,
)
from ai_backend_lab.infrastructure.order_number import UuidOrderNumberGenerator


def build_order_service(
    session_factory: sessionmaker[Session],
    risk_gateway: RiskGateway,
) -> OrderService:
    uow = SqlAlchemyUnitOfWork(session_factory)
    order_number_generator = UuidOrderNumberGenerator()
    return OrderService(uow, order_number_generator, risk_gateway)


def build_order_assistant_service(
    session_factory: sessionmaker[Session],
    llm_gateway: LLMGateway,
    risk_gateway: RiskGateway,
) -> OrderAssistantService:
    order_service = build_order_service(session_factory, risk_gateway)
    return OrderAssistantService(llm_gateway, order_service)


def build_order_command_gateway(
    backend: OrderCommandBackend,
    order_service: OrderService,
    grpc_channel: grpc.aio.Channel | None,
    timeout_seconds: float,
) -> OrderCommandGateway:
    if backend == "grpc":
        if grpc_channel is None:
            raise RuntimeError(
                "ORDER_COMMAND_BACKEND=grpc but no gRPC channel was created."
            )

        stub = order_service_pb2_grpc.OrderCommandServiceStub(grpc_channel)

        return GrpcOrderCommandGateway(
            stub=stub,
            timeout_seconds=timeout_seconds,
        )

    return LocalOrderCommandGateway(
        order_service=order_service,
    )


def build_order_agent_service(
    session_factory: sessionmaker[Session],
    llm: LLMGateway,
    risk_gateway: RiskGateway,
    max_steps: int,
    order_command_backend: OrderCommandBackend,
    grpc_channel: grpc.aio.Channel | None,
    order_command_timeout_seconds: float,
) -> OrderAgentService:
    order_service = build_order_service(
        session_factory=session_factory,
        risk_gateway=risk_gateway,
    )

    order_command_gateway = build_order_command_gateway(
        backend=order_command_backend,
        order_service=order_service,
        grpc_channel=grpc_channel,
        timeout_seconds=order_command_timeout_seconds,
    )

    get_order_tool = GetOrderTool(
        order_service=order_service,
    )

    cancel_order_tool = CancelOrderTool(
        order_command_gateway=order_command_gateway,
    )

    registry = ToolRegistry(
        tools=[
            get_order_tool,
            cancel_order_tool,
        ]
    )

    execution_store = SqlAlchemyToolExecutionStore(
        session_factory=session_factory,
    )

    executor = ToolExecutor(
        registry=registry,
        execution_store=execution_store,
    )

    return OrderAgentService(
        llm=llm,
        registry=registry,
        executor=executor,
        max_steps=max_steps,
    )


def build_agent_run_service(
    session_factory: sessionmaker[Session],
    llm: LLMGateway,
    risk_gateway: RiskGateway,
    max_steps: int,
    order_command_backend: OrderCommandBackend,
    grpc_channel: grpc.aio.Channel | None,
    order_command_timeout_seconds: float,
) -> AgentRunService:
    agent = build_order_agent_service(
        session_factory=session_factory,
        llm=llm,
        risk_gateway=risk_gateway,
        max_steps=max_steps,
        order_command_backend=order_command_backend,
        grpc_channel=grpc_channel,
        order_command_timeout_seconds=order_command_timeout_seconds,
    )

    store = SqlAlchemyAgentRunStore(
        session_factory=session_factory,
    )

    return AgentRunService(
        agent=agent,
        store=store,
    )
