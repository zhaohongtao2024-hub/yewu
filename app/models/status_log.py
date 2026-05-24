"""状态流转日志 ORM 模型（从 flow.py 中独立出来）"""

from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class CaseStatusLog(Base):
    """案例状态流转日志（双维度：一级+二级状态）"""
    __tablename__ = "case_status_logs"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    from_primary = Column(String(50), nullable=True, comment="变更前一级状态")
    from_secondary = Column(String(50), nullable=True, comment="变更前二级状态")
    to_primary = Column(String(50), nullable=False, comment="变更后一级状态")
    to_secondary = Column(String(50), nullable=False, comment="变更后二级状态")
    action = Column(String(100), nullable=False, comment="触发动作")
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="操作人")
    note = Column(Text, nullable=True, comment="备注")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    case = relationship("BizCase", back_populates="status_logs")
    operator = relationship("User", foreign_keys=[operator_id])
