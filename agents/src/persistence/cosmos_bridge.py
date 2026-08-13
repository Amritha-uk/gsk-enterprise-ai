"""Writes business-level records (WorkflowExecution status, AgentStep audit
records) into the same Cosmos DB document shapes the backend's repositories
read — see backend/src/infrastructure/persistence/cosmos_workflow_repository.py.
This is the wire contract between the two independently deployed services;
changing either side's field names without the other is a breaking change."""

from datetime import datetime, timezone
from uuid import uuid4

from azure.core.exceptions import ResourceNotFoundError
from azure.cosmos.aio import ContainerProxy

from core.logging import get_logger

logger = get_logger(__name__)


class CosmosWorkflowBridge:
    def __init__(self, workflow_executions_container: ContainerProxy, agent_executions_container: ContainerProxy) -> None:
        self._workflows = workflow_executions_container
        self._steps = agent_executions_container

    async def get_workflow_document(self, workflow_id: str) -> dict | None:
        try:
            return await self._workflows.read_item(item=workflow_id, partition_key=workflow_id)
        except ResourceNotFoundError:
            return None

    async def advance_stage(self, workflow_id: str, new_stage: str, risk_level: str | None = None) -> None:
        doc = await self.get_workflow_document(workflow_id)
        if doc is None:
            logger.error("workflow_document_missing", workflow_id=workflow_id)
            return

        doc["current_stage"] = new_stage
        doc["stage_history"] = [*doc.get("stage_history", []), new_stage]
        doc["updated_at"] = datetime.now(timezone.utc).isoformat()
        if risk_level is not None:
            doc["risk_level"] = risk_level
        if new_stage in ("human_approval_pending",) and doc.get("completed_at") is None:
            pass  # not terminal — completed_at is set by the backend on publish/reject
        await self._workflows.upsert_item(doc)

    async def record_agent_step(
        self,
        workflow_id: str,
        stage: str,
        agent_name: str,
        started_at: datetime,
        output_summary: str,
        succeeded: bool,
        error_message: str | None = None,
    ) -> None:
        item = {
            "id": str(uuid4()),
            "step_id": str(uuid4()),
            "workflow_id": workflow_id,
            "stage": stage,
            "agent_name": agent_name,
            "started_at": started_at.isoformat(),
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "input_summary": "",
            "output_summary": output_summary[:2000],
            "model_deployment_used": None,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "tool_calls": [],
            "succeeded": succeeded,
            "error_message": error_message,
        }
        await self._steps.upsert_item(item)
        logger.info("agent_step_recorded", workflow_id=workflow_id, agent_name=agent_name, succeeded=succeeded)
