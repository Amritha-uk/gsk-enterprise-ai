import json

from azure.servicebus import ServiceBusMessage
from azure.servicebus.aio import ServiceBusClient

from infrastructure.credential import get_credential


class ServiceBusPublisher:
    def __init__(self, namespace: str, client_id: str) -> None:
        fully_qualified_namespace = namespace if "." in namespace else f"{namespace}.servicebus.windows.net"
        self._client = ServiceBusClient(
            fully_qualified_namespace=fully_qualified_namespace, credential=get_credential(client_id)
        )

    async def publish_to_queue(self, queue_name: str, payload: dict, correlation_id: str | None = None) -> None:
        async with self._client.get_queue_sender(queue_name) as sender:
            await sender.send_messages(
                ServiceBusMessage(json.dumps(payload), content_type="application/json", correlation_id=correlation_id)
            )

    async def close(self) -> None:
        await self._client.close()
