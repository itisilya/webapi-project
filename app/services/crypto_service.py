import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.crypto import CryptoCurrency
from app.services.nats_service import nats_service
from config import settings
from datetime import datetime

# Получает данные из внешнего API и обновляет БД
async def fetch_crypto_data(db: AsyncSession):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(settings.EXTERNAL_API_URL, params=settings.API_PARAMS)
            response.raise_for_status()  # Выдаст ошибку, если API недоступно
            data = response.json()

            for item in data:
                # Проверяем, есть ли уже такая монета в базе
                stmt = select(CryptoCurrency).where(CryptoCurrency.coin_id == item["id"])
                result = await db.execute(stmt)
                db_coin = result.scalar_one_or_none()

                if db_coin:
                    # Обновляем существующую
                    db_coin.current_price = item["current_price"]
                    db_coin.last_updated = datetime.utcnow()
                else:
                    # Создаем новую запись
                    new_coin = CryptoCurrency(
                        coin_id=item["id"],
                        name=item["name"],
                        symbol=item["symbol"],
                        current_price=item["current_price"]
                    )
                    db.add(new_coin)

                # Публикуем событие в NATS для каждой монеты
                await nats_service.publish("crypto.prices", {
                    "coin_id": item["id"],
                    "price": item["current_price"],
                    "name": item["name"],
                    "time": datetime.utcnow().isoformat()
                })

            await db.commit()
            print(f"База данных успешно обновлена {datetime.utcnow()}")

        except Exception as e:
            print(f"Ошибка при получении данных: {e}")
            await db.rollback()