from dataclasses import dataclass

import pytest

from application.mediator import Mediator


@dataclass(frozen=True)
class _PingCommand:
    value: int


async def _ping_handler(command: _PingCommand) -> int:
    return command.value * 2


@pytest.mark.asyncio
async def test_mediator_dispatches_to_registered_handler():
    mediator = Mediator()
    mediator.register(_PingCommand, _ping_handler)

    result = await mediator.send(_PingCommand(value=21))

    assert result == 42


def test_mediator_rejects_duplicate_registration():
    mediator = Mediator()
    mediator.register(_PingCommand, _ping_handler)

    with pytest.raises(ValueError, match="already registered"):
        mediator.register(_PingCommand, _ping_handler)


@pytest.mark.asyncio
async def test_mediator_raises_for_unregistered_command():
    mediator = Mediator()

    @dataclass(frozen=True)
    class _UnregisteredCommand:
        pass

    with pytest.raises(ValueError, match="No handler registered"):
        await mediator.send(_UnregisteredCommand())
