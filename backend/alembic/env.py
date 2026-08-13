"""Alembic async migration runner — connects to PostgreSQL Flexible Server
using the same Entra ID token auth as the application (see
infrastructure/persistence/postgres/base.py). Run migrations with:
  cd backend && alembic upgrade head
Requires AZURE_POSTGRES_HOST / AZURE_POSTGRES_DATABASE / AZURE_CLIENT_ID env
vars set (Managed Identity locally requires `az login` instead)."""

import asyncio
import os
import sys
from logging.config import fileConfig

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from alembic import context
from sqlalchemy.ext.asyncio import AsyncEngine

from infrastructure.persistence.postgres.base import create_postgres_engine
from infrastructure.persistence.postgres.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_engine() -> AsyncEngine:
    return create_postgres_engine(
        host=os.environ["AZURE_POSTGRES_HOST"],
        database=os.environ.get("AZURE_POSTGRES_DATABASE", "gsk_eaip"),
        aad_username=os.environ.get("AZURE_POSTGRES_AAD_USERNAME", "gsk-eaip-backend"),
        client_id=os.environ.get("AZURE_CLIENT_ID"),
    )


def run_migrations_offline() -> None:
    context.configure(url="postgresql://", target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:  # noqa: ANN001
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = get_engine()
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
