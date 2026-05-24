"""知识库 ORM 模型（M6）"""

from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Boolean
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class KnowledgeArticle(Base):
    """知识库条目"""
    __tablename__ = "knowledge_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True, comment="标题")
    content = Column(Text, nullable=False, comment="内容（Markdown）")
    category = Column(String(50), nullable=True, comment="分类标签")
    business_type_code = Column(String(50), nullable=True, index=True, comment="关联业务类型标识")
    flow_step_name = Column(String(100), nullable=True, comment="关联流程步骤名称")
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    author = relationship("User", foreign_keys=[created_by])
