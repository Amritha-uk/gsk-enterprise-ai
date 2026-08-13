"""Async SQLAlchemy engine for PostgreSQL Flexible Server, authenticated with
Entra ID tokens (passwordAuth is disabled on the server — see
infrastructure/bicep/modules/postgresql.bicep authConfig.passwordAuth =
'Disabled'). Each new physical connection fetches a fresh AAD token and uses
it as the password, since tokens expire (~60-90 min) and a connection pool
must not reuse a stale one."""

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from infrastructure.azure.credential import get_sync_credential

_POSTGRES_AAD_SCOPE = "https://ossrdbms-aad.database.windows.net/.default"


def create_postgres_engine(host: str, database: str, aad_username: str, client_id: str | None) -> AsyncEngine:
    engine = create_async_engine(
        f"postgresql+asyncpg://{aad_username}@{host}:5432/{database}",
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=5,
        connect_args={"ssl": "require"},
    )

    # Sync credential deliberately: do_connect is a blocking callback that
    # SQLAlchemy's asyncpg dialect runs off the event loop thread via
    # greenlet — awaiting an async credential here would deadlock it.
    credential = get_sync_credential(client_id)

    @event.listens_for(engine.sync_engine, "do_connect")
    def _provide_token(_dialect, _conn_rec, _cargs, cparams) -> None:  # noqa: ANN001
        token = credential.get_token(_POSTGRES_AAD_SCOPE)
        cparams["password"] = token.token

    return engine


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
