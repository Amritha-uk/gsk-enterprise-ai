from abc import ABC, abstractmethod

from domain.events.domain_events import DomainEvent


class MessagePublisher(ABC):
    """Port over Service Bus (commands/queue work) — see
    infrastructure/messaging/service_bus_publisher.py."""

    @abstractmethod
    async def publish_to_queue(self, queue_name: str, event: DomainEvent) -> None: ...


class EventPublisher(ABC):
    """Port over Event Grid (fan-out notifications) — see
    infrastructure/messaging/event_grid_publisher.py."""

    @abstractmethod
    async def publish_event(self, event_type: str, subject: str, event: DomainEvent) -> None: ...
