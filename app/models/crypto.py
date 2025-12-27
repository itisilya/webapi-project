from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import DateTime, String, Float
from datetime import datetime
from app.db.database import Base


class CryptoCurrency(Base):
    __tablename__ = "crypto_currencies"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    coin_id: Mapped[str] = mapped_column(String, unique=True, index=True) # 'bitcoin'
    name: Mapped[str] = mapped_column(String) # 'Bitcoin'
    symbol: Mapped[str] = mapped_column(String) # 'btc'
    current_price: Mapped[float] = mapped_column(Float)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)