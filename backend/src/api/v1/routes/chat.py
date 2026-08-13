from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from application.dtos.chat_dto import ChatAnswerDto
from application.mediator import Mediator
from application.queries.chat_query import AskChatQuestionQuery
from api.dependencies.auth import get_current_principal
from api.dependencies.mediator import get_mediator
from infrastructure.auth.entra_id_jwt_validator import AuthenticatedPrincipal

router = APIRouter(prefix="/chat", tags=["chat"])


class AskChatQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@router.post("/ask", response_model=ChatAnswerDto)
async def ask_chat_question(
    body: AskChatQuestionRequest,
    mediator: Mediator = Depends(get_mediator),
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> ChatAnswerDto:
    query = AskChatQuestionQuery(question=body.question, asked_by=principal.object_id)
    return await mediator.send(query)
