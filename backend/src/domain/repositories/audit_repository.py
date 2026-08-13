from abc import ABC, abstractmethod

from domain.entities.audit_event import AuditEvent


class AuditRepository(ABC):
    @abstractmethod
    async def append(self, event: AuditEvent) -> None:
        """Audit events are append-only — no update/delete method exists by
        design, enforcing 21 CFR Part 11 immutability at the interface level."""
        ...

    @abstractmethod
    async def list_for_entity(self, entity_id: str, limit: int = 100) -> list[AuditEvent]: ...
