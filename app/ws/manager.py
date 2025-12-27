from fastapi import WebSocket
from typing import List
import json


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = [] # Список активных подключений (браузеров)

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"Новое подсоединение, всего: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        print(f"Соединение прервано, всего: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Отправка сообщения всем подключенным клиентам"""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass  # Если клиент отключился, но мы еще об этом не знаем

    async def nats_handler(self, msg):
        """CALLBACK для NATS. Выполняется автоматически, когда в NATS приходит сообщение"""

        data = json.loads(msg.data.decode()) # Декодируем байты обратно в словарь

        # Определяем тип уведомления на основе канала NATS (msg.subject)
        # msg.subject содержит "crypto.prices" или "crypto.manual"
        if msg.subject == "crypto.prices":
            notification_type = "price_update"
        elif msg.subject == "crypto.manual":
            notification_type = "manual_update"
        else:
            notification_type = "general_notification"

        print(f"Получено сообщение от NATS: {data}")

        # Пересылаем всем в браузер
        await self.broadcast({
            "type": notification_type,
            "data": data
        })


manager = ConnectionManager()