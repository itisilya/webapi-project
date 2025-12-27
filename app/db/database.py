from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from config import settings

# Создаем асинхронный движок для подключения к БД
engine = create_async_engine(settings.DATABASE_URL, future=True, echo=False)

# Создаем сессию для подключения к БД
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False # чтобы объекты не пропадали после сохранения в базу
)

# Базовый класс для моделей
class Base(DeclarativeBase):
    pass

# Зависимость для эндпоинтов
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()