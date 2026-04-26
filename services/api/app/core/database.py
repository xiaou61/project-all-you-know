from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

settings = get_settings()

engine_kwargs = {"pool_pre_ping": True}
if settings.analysis_execution_mode == "local":
    engine_kwargs["poolclass"] = NullPool

engine = create_async_engine(settings.database_url, **engine_kwargs)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    from app.models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if engine.dialect.name == "postgresql":
            await conn.execute(
                text(
                    "ALTER TABLE repositories "
                    "ADD COLUMN IF NOT EXISTS last_wiki_published_at TIMESTAMPTZ"
                )
            )
            await conn.execute(
                text(
                    "ALTER TABLE analysis_artifacts "
                    "ADD COLUMN IF NOT EXISTS schema_version VARCHAR(40) DEFAULT '1.0'"
                )
            )
            await conn.execute(
                text("ALTER TABLE analysis_artifacts ADD COLUMN IF NOT EXISTS title VARCHAR(160)")
            )
            await conn.execute(
                text("ALTER TABLE analysis_artifacts ADD COLUMN IF NOT EXISTS renderer VARCHAR(80)")
            )
