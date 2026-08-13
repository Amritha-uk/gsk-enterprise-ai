from dataclasses import asdict

from azure.core.exceptions import ResourceNotFoundError

from domain.entities.agent_step import AgentStep
from domain.entities.workflow_execution import WorkflowExecution
from domain.repositories.workflow_repository import WorkflowRepository
from domain.value_objects.risk_level import RiskLevel
from domain.value_objects.workflow_stage import WorkflowStage
from infrastructure.persistence.cosmos_client_factory import CosmosClientFactory

_WORKFLOW_CONTAINER = "workflow-executions"  # business aggregate; not to be confused with the
_STEPS_CONTAINER = "agent-executions"  # LangGraph-internal "workflow-checkpoints" container


def _workflow_to_item(workflow: WorkflowExecution) -> dict:
    item = asdict(workflow)
    item["id"] = workflow.workflow_id
    item["current_stage"] = workflow.current_stage.value
    item["risk_level"] = workflow.risk_level.value if workflow.risk_level else None
    item["started_at"] = workflow.started_at.isoformat()
    item["updated_at"] = workflow.updated_at.isoformat()
    item["completed_at"] = workflow.completed_at.isoformat() if workflow.completed_at else None
    item["stage_history"] = [s.value for s in workflow.stage_history]
    return item


def _workflow_from_item(item: dict) -> WorkflowExecution:
    from datetime import datetime

    return WorkflowExecution(
        workflow_id=item["workflow_id"],
        document_id=item["document_id"],
        thread_id=item["thread_id"],
        current_stage=WorkflowStage(item["current_stage"]),
        risk_level=RiskLevel(item["risk_level"]) if item.get("risk_level") else None,
        started_at=datetime.fromisoformat(item["started_at"]),
        updated_at=datetime.fromisoformat(item["updated_at"]),
        completed_at=datetime.fromisoformat(item["completed_at"]) if item.get("completed_at") else None,
        human_approvals=item.get("human_approvals", []),
        rejection_reason=item.get("rejection_reason"),
        stage_history=[WorkflowStage(s) for s in item.get("stage_history", [])],
    )


def _step_to_item(step: AgentStep) -> dict:
    item = asdict(step)
    item["id"] = step.step_id
    item["stage"] = step.stage.value
    item["started_at"] = step.started_at.isoformat()
    item["completed_at"] = step.completed_at.isoformat() if step.completed_at else None
    return item


def _step_from_item(item: dict) -> AgentStep:
    from datetime import datetime

    return AgentStep(
        step_id=item["step_id"],
        workflow_id=item["workflow_id"],
        stage=WorkflowStage(item["stage"]),
        agent_name=item["agent_name"],
        started_at=datetime.fromisoformat(item["started_at"]),
        completed_at=datetime.fromisoformat(item["completed_at"]) if item.get("completed_at") else None,
        input_summary=item.get("input_summary", ""),
        output_summary=item.get("output_summary", ""),
        model_deployment_used=item.get("model_deployment_used"),
        prompt_tokens=item.get("prompt_tokens", 0),
        completion_tokens=item.get("completion_tokens", 0),
        tool_calls=item.get("tool_calls", []),
        succeeded=item.get("succeeded"),
        error_message=item.get("error_message"),
    )


class CosmosWorkflowRepository(WorkflowRepository):
    def __init__(self, factory: CosmosClientFactory) -> None:
        self._workflows = factory.container(_WORKFLOW_CONTAINER)
        self._steps = factory.container(_STEPS_CONTAINER)

    async def get(self, workflow_id: str) -> WorkflowExecution | None:
        try:
            item = await self._workflows.read_item(item=workflow_id, partition_key=workflow_id)
        except ResourceNotFoundError:
            return None
        return _workflow_from_item(item)

    async def save(self, workflow: WorkflowExecution) -> None:
        await self._workflows.upsert_item(_workflow_to_item(workflow))

    async def list_pending_human_approval(self, limit: int = 50) -> list[WorkflowExecution]:
        query = (
            "SELECT TOP @limit * FROM c WHERE c.current_stage = @stage ORDER BY c.updated_at DESC"
        )
        params = [
            {"name": "@limit", "value": limit},
            {"name": "@stage", "value": WorkflowStage.HUMAN_APPROVAL_PENDING.value},
        ]
        items = self._workflows.query_items(query=query, parameters=params)
        return [_workflow_from_item(item) async for item in items]

    async def append_agent_step(self, step: AgentStep) -> None:
        await self._steps.upsert_item(_step_to_item(step))

    async def list_agent_steps(self, workflow_id: str) -> list[AgentStep]:
        query = "SELECT * FROM c WHERE c.workflow_id = @wid ORDER BY c.started_at ASC"
        items = self._steps.query_items(
            query=query,
            partition_key=workflow_id,
            parameters=[{"name": "@wid", "value": workflow_id}],
        )
        return [_step_from_item(item) async for item in items]
