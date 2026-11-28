from sqlalchemy.orm import declarative_base
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from data.config import ASYNC_DATABASE_URL


engine = create_async_engine(ASYNC_DATABASE_URL, pool_pre_ping=True)
# * expire_on_commit=False: objects are cached and read after the session
LocalSession = async_sessionmaker(engine, expire_on_commit=False)

Base = declarative_base()


async def commit_and_refresh(session: AsyncSession, model):
    """Commits and refreshes model instance and returns it."""
    await session.commit()
    await session.refresh(model)
    return model


async def add_commit_and_refresh(model):
    """Adds, commits and refreshes model instance and returns it."""
    async with LocalSession() as session:
        session.add(model)
        return await commit_and_refresh(session, model)
