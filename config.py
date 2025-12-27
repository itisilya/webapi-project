class Config:
    DATABASE_URL = "sqlite+aiosqlite:///./crypto_base.db" #База данных

    NATS_URL = "nats://127.0.0.1:4222" #NATS сервер

    EXTERNAL_API_URL = "https://api.coingecko.com/api/v3/coins/markets" #Внешнее API

    #Параметры для парсера
    API_PARAMS = {
        "vs_currency": "usd", #Валюта
        "ids": "bitcoin,ethereum,solana", #Название криптовалют
        "order": "market_cap_desc", #Сортировка по убыванию рыночной капитализации
        "per_page": 10, #Выдать 10 монет за раз
        "page": 1, #Номер станицы
        "sparkline": "false" #Отключение массива цен за последние 7 дней
    }


settings = Config()