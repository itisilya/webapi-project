import asyncio
from fastapi import FastAPI, Depends, WebSocket, WebSocketDisconnect, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import engine, Base, get_db
from app.models.crypto import CryptoCurrency
from app.schemas.crypto import CryptoRead, CryptoUpdate, CryptoCreate
from app.services.nats_service import nats_service
from app.services.crypto_service import fetch_crypto_data
from app.tasks.scheduler import crypto_update_task
from app.ws.manager import manager


tags_metadata = [
    {
        "name": "Просмотр данных",
        "description": "Эндпоинты для получения информации о курсах",
    },
    {
        "name": "Управление",
        "description": "Создание, изменение и удаление записей",
    },
    {
        "name": "Фоновые задачи",
        "description": "Принудительный запуск задач",
    },
]

app = FastAPI(
    title="Crypto Monitor NATS API",
    openapi_tags=tags_metadata
)

@app.on_event("startup")
async def startup_event():
    # Создаем таблицы в БД
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Подключаемся к NATS
    await nats_service.connect()

    # Подписываем на канал автоматических обновлений цен (фоновая задача)
    await nats_service.subscribe("crypto.prices", manager.nats_handler)

    # Подписываем на канал ручных изменений через REST API
    await nats_service.subscribe("crypto.manual", manager.nats_handler)

    # Запускаем фоновую задачу обновления цен
    asyncio.create_task(crypto_update_task())


@app.on_event("shutdown")
async def shutdown_event():
    await nats_service.close()


# REST API

@app.get("/items", response_model=list[CryptoRead], tags=["Просмотр данных"], summary="Список всех монет")
async def get_all_crypto(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CryptoCurrency))
    return result.scalars().all()


@app.get("/items/{id}", response_model=CryptoRead, tags=["Просмотр данных"], summary="Получить монету по числовому ID")
async def get_one_crypto_by_id(id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(CryptoCurrency).where(CryptoCurrency.id == id)
    result = await db.execute(stmt)
    coin = result.scalar_one_or_none()
    if not coin:
        raise HTTPException(status_code=404, detail="Coin not found")
    return coin

@app.get("/items/code/{coin_id}", response_model=CryptoRead, tags=["Просмотр данных"], summary="Получить монету по названию")
async def get_one_crypto_by_coin_id(coin_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(CryptoCurrency).where(CryptoCurrency.coin_id == coin_id)
    result = await db.execute(stmt)
    coin = result.scalar_one_or_none()
    if not coin:
        raise HTTPException(status_code=404, detail="Coin not found")
    return coin


@app.post("/items", response_model=CryptoRead, tags=["Управление"], summary="Создать новую монету")
async def create_crypto(item: CryptoCreate, db: AsyncSession = Depends(get_db)):
    # Проверяем, нет ли уже такой монеты
    stmt = select(CryptoCurrency).where(CryptoCurrency.coin_id == item.coin_id)
    existing = await db.execute(stmt)
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Coin already exists")

    new_coin = CryptoCurrency(**item.model_dump())
    db.add(new_coin)
    await db.commit()
    await db.refresh(new_coin)

    # Уведомляем систему через NATS
    await nats_service.publish("crypto.manual", {
        "action": "created",
        "coin_id": new_coin.coin_id,
        "price": new_coin.current_price
    })
    return new_coin


@app.patch("/items/{coin_id}", response_model=CryptoRead, tags=["Управление"], summary="Изменить данные о монете по названию")
async def update_crypto(coin_id: str, item_update: CryptoUpdate, db: AsyncSession = Depends(get_db)):
    stmt = select(CryptoCurrency).where(CryptoCurrency.coin_id == coin_id)
    result = await db.execute(stmt)
    coin = result.scalar_one_or_none()
    if not coin:
        raise HTTPException(status_code=404, detail="Coin not found")

    update_data = item_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(coin, key, value)

    await db.commit()
    await db.refresh(coin)

    # Уведомляем систему через NATS
    await nats_service.publish("crypto.manual", {
        "action": "updated",
        "coin_id": coin.coin_id,
        "price": coin.current_price
    })
    return coin


@app.delete("/items/{id}", tags=["Управление"], summary="Удалить монету по числовому ID")
async def delete_crypto_by_id(id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(CryptoCurrency).where(CryptoCurrency.id == id)
    result = await db.execute(stmt)
    coin = result.scalar_one_or_none()
    if not coin:
        raise HTTPException(status_code=404, detail="Coin not found")

    await db.delete(coin)
    await db.commit()

    # Уведомляем систему через NATS
    await nats_service.publish("crypto.manual", {
        "action": "deleted",
        "coin_id": id
    })
    return {"message": f"Coin {id} deleted"}

@app.delete("/items/code/{coin_id}", tags=["Управление"], summary="Удалить монету по названию")
async def delete_crypto_by_coin_id(coin_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(CryptoCurrency).where(CryptoCurrency.coin_id == coin_id)
    result = await db.execute(stmt)
    coin = result.scalar_one_or_none()
    if not coin:
        raise HTTPException(status_code=404, detail="Coin not found")

    await db.delete(coin)
    await db.commit()

    # Уведомляем систему через NATS
    await nats_service.publish("crypto.manual", {
        "action": "deleted",
        "coin_id": coin_id
    })
    return {"message": f"Coin {coin_id} deleted"}


@app.post("/tasks/run", tags=["Фоновые задачи"], summary="Принудительный запуск фоновой задачи")
async def run_manual_task(background_tasks: BackgroundTasks):
    """Принудительный запуск обновления через BackgroundTasks"""

    # Обертка, чтобы создать сессию БД внутри фоновой задачи
    async def wrapper():
        from app.db.database import AsyncSessionLocal
        async with AsyncSessionLocal() as db:
            await fetch_crypto_data(db)

    background_tasks.add_task(wrapper)
    return {"message": "Manual sync triggered"}


# WebSocket маршрут
@app.websocket("/ws/items")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Просто поддерживаем соединение
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)