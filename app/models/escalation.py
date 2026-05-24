"""升级处理 ORM 模型"""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Enum
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class EscalationStatus(str, enum.Enum):
    PENDING = "pending"          # 待处理
    PROCESSING = "processing"    # 处理中
    RESOLVED = "resolved"        # 已解决
    RESTORED = "restored"        # 已恢复（恢复流程后）


class Escalation(Base):
    """升级处理记录"""
    __tablename__ = "escalations"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    triggered_by = Column(Integer, ForeignKey("users.id"), nullable=False, comment="发起人")
    trigger_reason = Column(Text, nullable=False, comment="升级原因")
    interrupted_status = Column(String(50), nullable=False, comment="中断时的二级状态")
    interrupted_step = Column(Integer, nullable=True, comment="中断时的流程步骤序号")
    status = Column(Enum(EscalationStatus), default=EscalationStatus.PENDING)
    handler_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="处理人（管理者）")
    handler_opinion = Column(Text, nullable=True, comment="处理意见")
    resolution = Column(Text, nullable=True, comment="解决方案")
    new_executor_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="重新指派的执行人")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    resolved_at = Column(DateTime, nullable=True)

    case = relationship("BizCase", foreign_keys=[case_id])
    initiator = relationship("User", foreign_keys=[triggered_by])
    handler = relationship("User", foreign_keys=[handler_id])
    new_executor = relationship("User", foreign_keys=[new_executor_id])
