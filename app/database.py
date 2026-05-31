from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# The engine is the core interface to the database.
# Using async so the server doesn't block while waiting for SQLite.
engine = create_async_engine(settings.DATABASE_URL, echo=False)

# Session factory — each request gets its own session (like a transaction wrapper).
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    """Base class all ORM models inherit from. SQLAlchemy 2.0 style."""
    pass


async def get_db():
    """FastAPI dependency that yields a database session per request.

    The session is automatically closed when the request finishes,
    even if an exception occurs.
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
