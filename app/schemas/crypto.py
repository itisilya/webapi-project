from pydantic import BaseModel
from datetime import datetime
from typing import Optional

# Базовая схема с общими полями
class CryptoBase(BaseModel):
    coin_id: str
    name: str
    symbol: str
    current_price: float

# Схема для создания
class CryptoCreate(CryptoBase):
    pass

# Схема для обновления
class CryptoUpdate(BaseModel):
    current_price: Optional[float] = None
    name: Optional[str] = None

# Схема для чтения
class CryptoRead(CryptoBase):
    id: int
    last_updated: datetime

    class Config:
        from_attributes = True # Позволяет Pydantic читать данные прямо из моделей SQLAlchemy