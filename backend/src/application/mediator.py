"""Minimal CQRS mediator. API route handlers depend only on `Mediator`, never
on concrete command/query handlers — keeps the API layer thin and makes the
command/query pipeline the single place to add cross-cutting concerns
(audit logging, validation, retry) later without touching every route."""

from typing import Any, Awaitable, Callable, TypeVar

TCommand = TypeVar("TCommand")
TResult = TypeVar("TResult")

Handler = Callable[[Any], Awaitable[Any]]


class Mediator:
    def __init__(self) -> None:
        self._handlers: dict[type, Handler] = {}

    def register(self, command_type: type[TCommand], handler: Handler) -> None:
        if command_type in self._handlers:
            raise ValueError(f"Handler already registered for {command_type.__name__}")
        self._handlers[command_type] = handler

    async def send(self, command: TCommand) -> Any:
        handler = self._handlers.get(type(command))
        if handler is None:
            raise ValueError(f"No handler registered for {type(command).__name__}")
        return await handler(command)
