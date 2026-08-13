"""Repository port — implemented by infrastructure/persistence/cosmos_document_repository.py.
Application layer depends only on this interface (Dependency Inversion)."""

from abc import ABC, abstractmethod

from domain.entities.document import Document


class DocumentRepository(ABC):
    @abstractmethod
    async def get(self, document_id: str) -> Document | None: ...

    @abstractmethod
    async def save(self, document: Document) -> None: ...

    @abstractmethod
    async def list_by_status(self, status: str, limit: int = 50) -> list[Document]: ...
