from sqlalchemy import Column, BigInteger, String, Integer, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from src.infrastructure.database import Base
import uuid

class UserModel(Base):
    __tablename__ = "users"

    telegram_id = Column(BigInteger, primary_key=True, unique=True, nullable=False)
    username = Column(String(100), nullable=True)
    registered_at = Column(DateTime(timezone=True), nullable=False)

class TransactionModel(Base):
    __tablename__ = "transactions"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False, index=True)
    amount = Column(Integer, nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(50), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, index=True)
    is_corrected = Column(Boolean, default=False, nullable=False)