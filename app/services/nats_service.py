import nats
import json
from config import settings


class NATSService:
    def __init__(self):
        self.nc = None #Объект соединения с NATS

    async def connect(self): #Установка соединения с сервером NATS
        try:
            self.nc = await nats.connect(settings.NATS_URL)
            print(f"Подключено к серверу NATS по адресу {settings.NATS_URL}")
        except Exception as e:
            print(f"Подключение завершилось ошибкой: {e}")

    async def publish(self, subject: str, data: dict): #Публикация сообщения в определенную тему
        if self.nc:
            # Превращаем словарь в JSON-строку и кодируем в байты
            payload = json.dumps(data).encode()
            await self.nc.publish(subject, payload)
            print(f"Сообщение отправлено: {subject} | {data}")

    async def subscribe(self, subject: str, callback): #Подписка на тему, при получении сообщения выполнится callback
        if self.nc:
            await self.nc.subscribe(subject, cb=callback)
            print(f"Произошла подписка на {subject}")

    async def close(self): #Закрытие соединения
        if self.nc:
            await self.nc.close()

nats_service = NATSService()