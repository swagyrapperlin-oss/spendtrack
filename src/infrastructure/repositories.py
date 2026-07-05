from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from src.domain.entities import User, Transaction
from src.infrastructure.models import UserModel, TransactionModel
from typing import Optional, List, Dict
from datetime import datetime

class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, telegram_id: int) -> Optional[User]:
        result = await self.session.execute(select(UserModel).where(UserModel.telegram_id == telegram_id))
        model = result.scalar_one_or_none()
        if model:
            return User(telegram_id=model.telegram_id, username=model.username, registered_at=model.registered_at)
        return None

    async def save(self, user: User) -> None:
        model = UserModel(telegram_id=user.telegram_id, username=user.username, registered_at=user.registered_at)
        await self.session.merge(model)

    async def delete_user_data(self, telegram_id: int) -> None:
        result = await self.session.execute(select(UserModel).where(UserModel.telegram_id == telegram_id))
        model = result.scalar_one_or_none()
        if model:
            await self.session.delete(model)

class TransactionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, tx: Transaction) -> None:
        model = TransactionModel(
            id=tx.id,
            user_id=tx.user_id,
            amount=tx.amount,
            description=tx.description,
            category=tx.category,
            created_at=tx.created_at,
            is_corrected=tx.is_corrected
        )
        await self.session.merge(model)

    async def get_daily_summary(self, user_id: int) -> List[Dict]:
        today = datetime.utcnow().date()
        result = await self.session.execute(
            select(TransactionModel.category, func.sum(TransactionModel.amount).label("total"))
            .where(TransactionModel.user_id == user_id)
            .where(func.date(TransactionModel.created_at) == today)
            .group_by(TransactionModel.category)
        )
        return [{"category": row[0], "total": row[1]} for row in result.all()]

    async def get_all_transactions_raw(self, user_id: int):
        # Ambil semua transaksi user urut dari yang terbaru
        query = select(TransactionModel).where(TransactionModel.user_id == user_id).order_by(TransactionModel.created_at.desc())
        result = await self.session.execute(query)
        return result.scalars().all()