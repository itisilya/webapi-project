
# Crypto Monitor: REST API + WebSocket + NATS

Асинхронный backend-сервис на **FastAPI**, реализующий мониторинг курсов криптовалют в реальном времени. В проекте были использованы брокер сообщений **NATS** для связи фоновых задач, REST API и протокол WebSocket.

---

## Технологический стек
*   **Framework:** FastAPI
*   **Database:** SQLite (через асинхронный движок SQLAlchemy + aiosqlite)
*   **Message Broker:** NATS.io
*   **HTTP Client:** HTTPX (для парсинга внешнего API)
*   **Validation:** Pydantic v2
*   **Server:** Uvicorn

---

## Инструкция по запуску

### 1. Подготовка окружения
Убедитесь, что у вас установлен **Python 3.10+** и **NATS Server**.

### 2. Установка зависимостей
```bash
pip install -r requirements.txt

```
### 3. Запуск NATS Server
В отдельном терминале запустите сервер NATS (в режиме логирования, чтобы видеть перемещение сообщений):
```bash
nats-server -V
```

### 4. Запуск приложения
```bash
uvicorn app.main:app --reload
```

## Документация API (Swagger)

После запуска документация доступна по адресу: http://127.0.0.1:8000/docs

Реализованные эндпоинты:

- GET /items — получить список всех монет в базе
- GET /items/{id} — получить информацию о конкретной монете по числовому ID
- GET /items/code/{coin_id} — получить информацию о конкретной монете по названию

- POST /items — добавить новую монету вручную
- DELETE /items/{id} — удалить монету из мониторинга по числовому ID
- DELETE /items/code/{coin_id} — удалить монету из мониторинга по названию
- PATCH /items/{coin_id} — обновить данные монеты

- POST /tasks/run — принудительно запустить фоновую задачу парсинга.

