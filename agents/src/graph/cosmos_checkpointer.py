"""Cosmos DB-backed LangGraph checkpointer.

LangGraph ships first-party checkpointers for Postgres/SQLite/Redis but not
Cosmos DB, so this implements `BaseCheckpointSaver` directly against the
`workflow-checkpoints` container (partition key `/thread_id` — see
infrastructure/bicep/modules/cosmos-db.bicep). One document per
(thread_id, checkpoint_ns, checkpoint_id); pending writes are stored as a
second document type in the same container/partition so a crashed worker can
resume a thread with a single partition-scoped query.

IMPORTANT: langgraph-checkpoint's `BaseCheckpointSaver` ABI has shifted across
minor versions (0.2.x vs 1.x). This targets langgraph-checkpoint==2.0.9 (see
agents/pyproject.toml) — re-verify method signatures against that exact
version with `pip show langgraph-checkpoint` before relying on this in
production; there is no way to execute/import-check it in this environment.
"""

from typing import Any, AsyncIterator, Optional

from azure.core.exceptions import ResourceNotFoundError
from azure.cosmos.aio import ContainerProxy
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
)
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer


class CosmosCheckpointSaver(BaseCheckpointSaver):
    def __init__(self, container: ContainerProxy) -> None:
        super().__init__(serde=JsonPlusSerializer())
        self._container = container

    def _checkpoint_doc_id(self, thread_id: str, checkpoint_ns: str, checkpoint_id: str) -> str:
        return f"checkpoint::{thread_id}::{checkpoint_ns}::{checkpoint_id}"

    def _writes_doc_id(self, thread_id: str, checkpoint_ns: str, checkpoint_id: str, task_id: str) -> str:
        return f"writes::{thread_id}::{checkpoint_ns}::{checkpoint_id}::{task_id}"

    async def aget_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = config["configurable"].get("checkpoint_id")

        if checkpoint_id:
            doc_id = self._checkpoint_doc_id(thread_id, checkpoint_ns, checkpoint_id)
            try:
                doc = await self._container.read_item(item=doc_id, partition_key=thread_id)
            except ResourceNotFoundError:
                return None
        else:
            query = (
                "SELECT * FROM c WHERE c.thread_id = @tid AND c.checkpoint_ns = @ns "
                "AND c.doc_type = 'checkpoint' ORDER BY c.ts DESC OFFSET 0 LIMIT 1"
            )
            params = [{"name": "@tid", "value": thread_id}, {"name": "@ns", "value": checkpoint_ns}]
            docs = self._container.query_items(query=query, partition_key=thread_id, parameters=params)
            doc = None
            async for d in docs:
                doc = d
                break
            if doc is None:
                return None

        checkpoint: Checkpoint = self.serde.loads_typed((doc["checkpoint_type"], doc["checkpoint_blob"]))
        metadata: CheckpointMetadata = self.serde.loads_typed((doc["metadata_type"], doc["metadata_blob"]))

        writes_query = (
            "SELECT * FROM c WHERE c.thread_id = @tid AND c.checkpoint_ns = @ns "
            "AND c.checkpoint_id = @cid AND c.doc_type = 'writes'"
        )
        params = [
            {"name": "@tid", "value": thread_id},
            {"name": "@ns", "value": checkpoint_ns},
            {"name": "@cid", "value": doc["checkpoint_id"]},
        ]
        pending_writes = []
        async for w in self._container.query_items(
            query=writes_query, partition_key=thread_id, parameters=params
        ):
            pending_writes.append(
                (w["task_id"], w["channel"], self.serde.loads_typed((w["value_type"], w["value_blob"])))
            )

        return CheckpointTuple(
            config={
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_ns": checkpoint_ns,
                    "checkpoint_id": doc["checkpoint_id"],
                }
            },
            checkpoint=checkpoint,
            metadata=metadata,
            parent_config=(
                {
                    "configurable": {
                        "thread_id": thread_id,
                        "checkpoint_ns": checkpoint_ns,
                        "checkpoint_id": doc["parent_checkpoint_id"],
                    }
                }
                if doc.get("parent_checkpoint_id")
                else None
            ),
            pending_writes=pending_writes,
        )

    async def alist(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> AsyncIterator[CheckpointTuple]:
        thread_id = config["configurable"]["thread_id"] if config else None
        if thread_id is None:
            return
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "") if config else ""

        query = (
            "SELECT * FROM c WHERE c.thread_id = @tid AND c.checkpoint_ns = @ns "
            "AND c.doc_type = 'checkpoint' ORDER BY c.ts DESC"
        )
        params = [{"name": "@tid", "value": thread_id}, {"name": "@ns", "value": checkpoint_ns}]
        count = 0
        async for doc in self._container.query_items(query=query, partition_key=thread_id, parameters=params):
            if limit is not None and count >= limit:
                break
            checkpoint = self.serde.loads_typed((doc["checkpoint_type"], doc["checkpoint_blob"]))
            metadata = self.serde.loads_typed((doc["metadata_type"], doc["metadata_blob"]))
            yield CheckpointTuple(
                config={
                    "configurable": {
                        "thread_id": thread_id,
                        "checkpoint_ns": checkpoint_ns,
                        "checkpoint_id": doc["checkpoint_id"],
                    }
                },
                checkpoint=checkpoint,
                metadata=metadata,
                parent_config=None,
                pending_writes=[],
            )
            count += 1

    async def aput(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        parent_checkpoint_id = config["configurable"].get("checkpoint_id")

        checkpoint_type, checkpoint_blob = self.serde.dumps_typed(checkpoint)
        metadata_type, metadata_blob = self.serde.dumps_typed(metadata)

        doc = {
            "id": self._checkpoint_doc_id(thread_id, checkpoint_ns, checkpoint["id"]),
            "doc_type": "checkpoint",
            "thread_id": thread_id,
            "checkpoint_ns": checkpoint_ns,
            "checkpoint_id": checkpoint["id"],
            "parent_checkpoint_id": parent_checkpoint_id,
            "ts": checkpoint["ts"],
            "checkpoint_type": checkpoint_type,
            "checkpoint_blob": checkpoint_blob,
            "metadata_type": metadata_type,
            "metadata_blob": metadata_blob,
        }
        await self._container.upsert_item(doc)

        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint["id"],
            }
        }

    async def aput_writes(
        self, config: RunnableConfig, writes: list[tuple[str, Any]], task_id: str, task_path: str = ""
    ) -> None:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = config["configurable"]["checkpoint_id"]

        for idx, (channel, value) in enumerate(writes):
            value_type, value_blob = self.serde.dumps_typed(value)
            doc = {
                "id": f"{self._writes_doc_id(thread_id, checkpoint_ns, checkpoint_id, task_id)}::{idx}",
                "doc_type": "writes",
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint_id,
                "task_id": task_id,
                "task_path": task_path,
                "channel": channel,
                "value_type": value_type,
                "value_blob": value_blob,
            }
            await self._container.upsert_item(doc)
