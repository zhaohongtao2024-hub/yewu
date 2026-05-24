"""通知 Pydantic Schema"""

from datetime import datetime
from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: int
    user_id: int
    case_id: int | None = None
    type: str
    title: str
    content: str | None = None
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UnreadCount(BaseModel):
    """未读通知计数"""
    count: int
