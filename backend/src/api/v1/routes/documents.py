from fastapi import APIRouter, Depends, File, UploadFile

from application.commands.upload_document import UploadDocumentCommand
from application.dtos.document_dto import DocumentDto
from application.mediator import Mediator
from application.queries.get_document import GetDocumentQuery
from api.dependencies.auth import get_current_principal
from api.dependencies.mediator import get_mediator
from infrastructure.auth.entra_id_jwt_validator import AuthenticatedPrincipal

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=DocumentDto, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    mediator: Mediator = Depends(get_mediator),
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> DocumentDto:
    file_bytes = await file.read()
    command = UploadDocumentCommand(
        title=file.filename or "untitled",
        content_type=file.content_type or "application/octet-stream",
        uploaded_by=principal.object_id,
        file_bytes=file_bytes,
    )
    return await mediator.send(command)


@router.get("/{document_id}", response_model=DocumentDto)
async def get_document(
    document_id: str,
    mediator: Mediator = Depends(get_mediator),
    _principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> DocumentDto:
    return await mediator.send(GetDocumentQuery(document_id=document_id))
