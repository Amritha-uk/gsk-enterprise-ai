from dataclasses import asdict
from uuid import uuid4

from azure.eventgrid import EventGridEvent
from azure.eventgrid.aio import EventGridPublisherClient

from application.interfaces.message_publisher import EventPublisher
from domain.events.domain_events import DomainEvent
from infrastructure.azure.credential import get_credential


class AzureEventGridPublisher(EventPublisher):
    def __init__(self, topic_endpoint: str, client_id: str | None) -> None:
        self._client = EventGridPublisherClient(topic_endpoint, get_credential(client_id))

    async def publish_event(self, event_type: str, subject: str, event: DomainEvent) -> None:
        payload = asdict(event)
        payload["occurred_at"] = event.occurred_at.isoformat()
        grid_event = EventGridEvent(
            id=str(uuid4()),
            subject=subject,
            data=payload,
            event_type=event_type,
            data_version="1.0",
        )
        await self._client.send(grid_event)

    async def close(self) -> None:
        await self._client.close()
