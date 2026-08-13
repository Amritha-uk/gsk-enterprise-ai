from fastapi import Request

from application.mediator import Mediator


def get_mediator(request: Request) -> Mediator:
    return request.app.state.container.mediator
