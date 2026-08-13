"""Audit event persistence — append-only by contract (no update/upsert of an
existing id; every write is a new item), satisfying 21 CFR Part 11
immutable-record requirements. TTL on the container is 7 years (see
infrastructure/bicep/modules/cosmos-db.bicep)."""

from datetime import datetime

from domain.entities.audit_event import AuditAction, AuditEvent
from domain.repositories.audit_repository import AuditRepository
from infrastructure.persistence.cosmos_client_factory import CosmosClientFactory

_CONTAINER = "audit-events"


def _to_item(event: AuditEvent) -> dict:
    return {
        "id": event.event_id,
        "entity_id": event.entity_id,
        "action": event.action.value,
        "actor_id": event.actor_id,
        "actor_type": event.actor_type,
        "occurred_at": event.occurred_at.isoformat(),
        "before_state": event.before_state,
        "after_state": event.after_state,
        "correlation_id": event.correlation_id,
        "ip_address": event.ip_address,
    }


def _from_item(item: dict) -> AuditEvent:
    return AuditEvent(
        event_id=item["id"],
        entity_id=item["entity_id"],
        action=AuditAction(item["action"]),
        actor_id=item["actor_id"],
        actor_type=item["actor_type"],
        occurred_at=datetime.fromisoformat(item["occurred_at"]),
        before_state=item.get("before_state"),
        after_state=item.get("after_state"),
        correlation_id=item.get("correlation_id"),
        ip_address=item.get("ip_address"),
    )


class CosmosAuditRepository(AuditRepository):
    def __init__(self, factory: CosmosClientFactory) -> None:
        self._container = factory.container(_CONTAINER)

    async def append(self, event: AuditEvent) -> None:
        # create_item (not upsert) — an attempt to reuse an event_id fails
        # loudly rather than silently overwriting an existing audit record.
        await self._container.create_item(_to_item(event))

    async def list_for_entity(self, entity_id: str, limit: int = 100) -> list[AuditEvent]:
        query = "SELECT TOP @limit * FROM c WHERE c.entity_id = @id ORDER BY c.occurred_at DESC"
        items = self._container.query_items(
            query=query,
            partition_key=entity_id,
            parameters=[{"name": "@limit", "value": limit}, {"name": "@id", "value": entity_id}],
        )
        return [_from_item(item) async for item in items]
