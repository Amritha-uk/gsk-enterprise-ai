from dataclasses import asdict

from application.queries.get_workflow_status import GetAuditTrailQuery
from domain.repositories.audit_repository import AuditRepository


class GetAuditTrailHandler:
    def __init__(self, audit_repository: AuditRepository) -> None:
        self._audit = audit_repository

    async def handle(self, query: GetAuditTrailQuery) -> list[dict]:
        events = await self._audit.list_for_entity(query.entity_id, query.limit)
        return [
            {**asdict(e), "occurred_at": e.occurred_at.isoformat(), "action": e.action.value}
            for e in events
        ]
