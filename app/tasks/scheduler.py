import asyncio
from app.services.crypto_service import fetch_crypto_data
from app.db.database import AsyncSessionLocal


async def crypto_update_task(): #Бесконечный цикл для фонового обновления данных
    while True:
        async with AsyncSessionLocal() as db:
            await fetch_crypto_data(db)

        await asyncio.sleep(120) # Ждем 2 минуты перед следующим обновлением