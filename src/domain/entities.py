from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID, uuid4

class User:
    def __init__(self, telegram_id: int, username: Optional[str], registered_at: Optional[datetime] = None):
        self.telegram_id = telegram_id
        self.username = username
        self.registered_at = registered_at or datetime.utcnow()

class Transaction:
    def __init__(
        self,
        user_id: int,
        amount: int,
        description: str,
        category: str,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        is_corrected: bool = False
    ):
        self.id = id or uuid4()
        self.user_id = user_id
        self.amount = amount
        self.description = description
        self.category = category
        self.created_at = created_at or datetime.utcnow()
        self.is_corrected = is_corrected

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "amount": self.amount,
            "description": self.description,
            "category": self.category,
            "created_at": self.created_at.isoformat(),
            "is_corrected": self.is_corrected
        }