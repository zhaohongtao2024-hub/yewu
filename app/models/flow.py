"""流程引擎 ORM 模型"""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Enum, Boolean
)
from sqlalchemy.orm import relationship

from app.core.database import Base


# ── 业务领域 ──────────────────────────────────────────

class Domain(Base):
    """业务领域（如：工商、财税、公共）"""
    __tablename__ = "domains"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True, comment="领域标识")
    name = Column(String(50), nullable=False, comment="领域名称")
    icon = Column(String(10), nullable=True, comment="图标 emoji")
    color = Column(String(20), nullable=True, comment="显示颜色")
    sort_order = Column(Integer, default=0, comment="排序")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    business_types = relationship("BusinessType", back_populates="domain_ref")


# ── 业务类型 ──────────────────────────────────────────

class BusinessType(Base):
    """业务类型（如：公司变更 > 法人变更）"""
    __tablename__ = "business_types"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True, comment="类型标识")
    name = Column(String(100), nullable=False, comment="类型名称")
    parent_id = Column(Integer, ForeignKey("business_types.id"), nullable=True, comment="上级类型 ID")
    description = Column(Text, nullable=True)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=True, comment="所属领域 ID")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    parent = relationship("BusinessType", remote_side="BusinessType.id")
    domain_ref = relationship("Domain", back_populates="business_types")
    workflow_templates = relationship("WorkflowTemplate", back_populates="business_type")


# ── 流程模板 ──────────────────────────────────────────

class WorkflowTemplate(Base):
    """流程模板（每个二级业务类型对应一套流程）"""
    __tablename__ = "workflow_templates"

    id = Column(Integer, primary_key=True, index=True)
    business_type_id = Column(Integer, ForeignKey("business_types.id"), nullable=False)
    name = Column(String(100), nullable=False, comment="模板名称")
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    business_type = relationship("BusinessType", back_populates="workflow_templates")
    steps = relationship(
        "WorkflowTemplateStep", back_populates="template",
        cascade="all, delete-orphan", order_by="WorkflowTemplateStep.step_no",
    )


class WorkflowTemplateStep(Base):
    """流程模板步骤定义"""
    __tablename__ = "workflow_template_steps"

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("workflow_templates.id", ondelete="CASCADE"), nullable=False)
    step_no = Column(Integer, nullable=False, comment="步骤顺序（从 1 开始）")
    step_name = Column(String(100), nullable=False, comment="步骤名称")
    description = Column(Text, nullable=True, comment="步骤说明/操作指引")
    need_customer_confirm = Column(
        Boolean, default=False,
        comment="该步骤完成后是否需要客户确认",
    )
    required_materials = Column(Text, nullable=True, comment="需要的资料说明")
    expected_hours = Column(Integer, nullable=True, comment="预期完成时限(小时)，超时预警预留")

    template = relationship("WorkflowTemplate", back_populates="steps")


# ── 流程实例 ──────────────────────────────────────────

class CaseWorkflowStatus(str, enum.Enum):
    RUNNING = "running"                    # 运行中
    PENDING_CONFIRM = "pending_confirm"    # 待客户确认
    COMPLETED = "completed"                # 已完成
    ESCALATED = "escalated"                # 已升级


class CaseWorkflow(Base):
    """案例流程实例（一案一流程）"""
    __tablename__ = "case_workflows"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), unique=True, nullable=False)
    template_id = Column(Integer, ForeignKey("workflow_templates.id"), nullable=False)
    total_steps = Column(Integer, nullable=False, comment="总步骤数")
    current_step = Column(Integer, default=1, comment="当前步骤序号")
    status = Column(Enum(CaseWorkflowStatus), default=CaseWorkflowStatus.RUNNING)
    executor_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="执行人")
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)

    case = relationship("BizCase", back_populates="workflow")
    template = relationship("WorkflowTemplate")
    executor = relationship("User", foreign_keys=[executor_id])
    steps = relationship(
        "CaseWorkflowStep", back_populates="workflow",
        cascade="all, delete-orphan", order_by="CaseWorkflowStep.step_no",
    )


# ── 流程实例步骤记录 ──────────────────────────────────

class WorkflowStepStatus(str, enum.Enum):
    PENDING = "pending"                    # 待执行
    IN_PROGRESS = "in_progress"            # 执行中
    PENDING_CONFIRM = "pending_confirm"    # 待客户确认
    COMPLETED = "completed"                # 已完成
    ROLLED_BACK = "rolled_back"            # 已退回


class CaseWorkflowStep(Base):
    """案例流程步骤实例记录"""
    __tablename__ = "case_workflow_steps"

    id = Column(Integer, primary_key=True, index=True)
    case_workflow_id = Column(Integer, ForeignKey("case_workflows.id", ondelete="CASCADE"), nullable=False)
    template_step_id = Column(Integer, ForeignKey("workflow_template_steps.id"), nullable=False)
    step_no = Column(Integer, nullable=False, comment="步骤序号")
    step_name = Column(String(100), nullable=False, comment="步骤名称")
    status = Column(Enum(WorkflowStepStatus), default=WorkflowStepStatus.PENDING)
    executor_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="本步骤执行人")
    result = Column(Text, nullable=True, comment="步骤执行结果")
    # 客户确认
    customer_confirmed = Column(Boolean, nullable=True, comment="客户是否确认(NULL=未请求/True/False)")
    customer_feedback = Column(Text, nullable=True, comment="客户确认意见")
    # 时间
    started_at = Column(DateTime, nullable=True)
    submitted_at = Column(DateTime, nullable=True, comment="提交时间")
    confirmed_at = Column(DateTime, nullable=True, comment="客户确认时间")

    workflow = relationship("CaseWorkflow", back_populates="steps")
    template_step = relationship("WorkflowTemplateStep")
    executor = relationship("User", foreign_keys=[executor_id])
