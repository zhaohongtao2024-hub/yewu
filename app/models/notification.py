"""通知记录 ORM 模型"""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Enum
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class NotificationType(str, enum.Enum):
    STATUS_CHANGE = "status_change"        # 案例状态变更
    TASK_ASSIGN = "task_assign"            # 新任务分配
    ESCALATION = "escalation"              # 升级处理
    CONFIRM_REQUEST = "confirm_request"    # 客户确认请求
    TIMEOUT = "timeout"                    # 超时预警


class Notification(Base):
    """通知记录"""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True, comment="接收人")
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=True, comment="关联案例")
    type = Column(Enum(NotificationType), nullable=False, comment="通知类型")
    title = Column(String(200), nullable=False, comment="通知标题")
    content = Column(Text, nullable=True, comment="通知内容")
    is_read = Column(Boolean, default=False, comment="是否已读")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", foreign_keys=[user_id])
    case = relationship("BizCase", foreign_keys=[case_id])
