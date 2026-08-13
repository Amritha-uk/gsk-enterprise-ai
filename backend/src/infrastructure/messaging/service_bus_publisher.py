import json
from dataclasses import asdict

from azure.servicebus import ServiceBusMessage
from azure.servicebus.aio import ServiceBusClient

from application.interfaces.message_publisher import MessagePublisher
from domain.events.domain_events import DomainEvent
from infrastructure.azure.credential import get_credential


def _serialize(event: DomainEvent) -> str:
    payload = asdict(event)
    payload["occurred_at"] = event.occurred_at.isoformat()
    payload["event_type"] = type(event).__name__
    return json.dumps(payload)


class AzureServiceBusPublisher(MessagePublisher):
    def __init__(self, namespace: str, client_id: str | None) -> None:
        fully_qualified_namespace = namespace if "." in namespace else f"{namespace}.servicebus.windows.net"
        self._client = ServiceBusClient(
            fully_qualified_namespace=fully_qualified_namespace, credential=get_credential(client_id)
        )

    async def publish_to_queue(self, queue_name: str, event: DomainEvent) -> None:
        async with self._client.get_queue_sender(queue_name) as sender:
            message = ServiceBusMessage(
                _serialize(event),
                content_type="application/json",
                correlation_id=event.correlation_id,
            )
            await sender.send_messages(message)

    async def close(self) -> None:
        await self._client.close()
