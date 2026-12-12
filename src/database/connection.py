"""Подключение к PostgreSQL.

Создание асинхронного движка SQLAlchemy и фабрики сессий.
Движок не открывает соединение при импорте: подключение устанавливается
при первом запросе.
"""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.utils.config import DATABASE_URL

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Отдаёт сессию на время запроса и закрывает её после.

    Используется как зависимость (Depends) в обработчиках и сервисах.
    """

    async with async_session_factory() as session:
        yield session
