"""业务案例 ORM 模型（原 order.py）"""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Enum, Float, Boolean
)
from sqlalchemy.orm import relationship

from app.core.database import Base


# ── 状态枚举 ──────────────────────────────────────────

class CasePrimaryStatus(str, enum.Enum):
    """一级状态"""
    INTENTION = "intention"          # 意向阶段
    PROCESSING = "processing"       # 办理阶段
    ESCALATED = "escalated"         # 升级处理
    COMPLETED = "completed"         # 完成阶段


class CaseSecondaryStatus(str, enum.Enum):
    """二级状态"""
    # 意向阶段
    NEGOTIATING = "negotiating"                    # 洽谈中
    MATERIAL_PENDING = "material_pending"           # 资料待提供
    PENDING_CONTRACT = "pending_contract"           # 待签约付款
    # 办理阶段
    PROJECT_STARTED = "project_started"            # 已立项
    FLOW_EXECUTING = "flow_executing"              # 流程执行中
    PENDING_CONFIRM = "pending_confirm"            # 待客户确认
    # 升级处理
    ESCALATION = "escalation"                      # 升级处理
    # 完成阶段
    PROCESS_DONE = "process_done"                  # 处理完成
    READY_FOR_HANDOVER = "ready_for_handover"      # 实际工作准备就绪


# 一级/二级状态映射
STATUS_MAPPING = {
    CasePrimaryStatus.INTENTION: [
        CaseSecondaryStatus.NEGOTIATING,
        CaseSecondaryStatus.MATERIAL_PENDING,
        CaseSecondaryStatus.PENDING_CONTRACT,
    ],
    CasePrimaryStatus.PROCESSING: [
        CaseSecondaryStatus.PROJECT_STARTED,
        CaseSecondaryStatus.FLOW_EXECUTING,
        CaseSecondaryStatus.PENDING_CONFIRM,
    ],
    CasePrimaryStatus.ESCALATED: [
        CaseSecondaryStatus.ESCALATION,
    ],
    CasePrimaryStatus.COMPLETED: [
        CaseSecondaryStatus.PROCESS_DONE,
        CaseSecondaryStatus.READY_FOR_HANDOVER,
    ],
}


def get_primary_status(secondary: CaseSecondaryStatus) -> CasePrimaryStatus:
    """根据二级状态推导一级状态"""
    for primary, secondaries in STATUS_MAPPING.items():
        if secondary in secondaries:
            return primary
    raise ValueError(f"未知二级状态: {secondary}")


# ── 状态流转规则 ──────────────────────────────────────

# action -> (from_secondary, to_secondary) 的合法转换
STATUS_TRANSITIONS = {
    "发送资料": (CaseSecondaryStatus.NEGOTIATING, CaseSecondaryStatus.MATERIAL_PENDING),
    "更新跟进结果": (CaseSecondaryStatus.MATERIAL_PENDING, CaseSecondaryStatus.PENDING_CONTRACT),
    "确认签约付款完成": (CaseSecondaryStatus.PENDING_CONTRACT, CaseSecondaryStatus.PROJECT_STARTED),
    "分配执行流程": (CaseSecondaryStatus.PROJECT_STARTED, CaseSecondaryStatus.FLOW_EXECUTING),
    "确认移交": (CaseSecondaryStatus.PROCESS_DONE, CaseSecondaryStatus.READY_FOR_HANDOVER),
}


# ── 案例-业务类型 多对多关联 ──────────────────────────

class CaseBusinessType(Base):
    """案例与业务类型的关联表（一笔业务可多选类型）"""
    __tablename__ = "case_business_types"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    business_type_id = Column(Integer, ForeignKey("business_types.id"), nullable=False)

    case = relationship("BizCase", back_populates="business_type_items")
    business_type = relationship("BusinessType")


# ── 业务案例主表 ──────────────────────────────────────

class BizCase(Base):
    """业务案例主记录"""
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    case_no = Column(String(50), unique=True, nullable=False, index=True, comment="案例编号")
    title = Column(String(200), nullable=False, comment="案例标题")
    description = Column(Text, nullable=True, comment="详细需求描述")

    # 关联公司（一案一公司）
    company_id = Column(Integer, ForeignKey("customer_companies.id"), nullable=True, comment="关联公司")
    is_new_company = Column(Boolean, default=False, comment="是否新公司（本次登记）")

    # 状态
    primary_status = Column(
        Enum(CasePrimaryStatus), nullable=False,
        default=CasePrimaryStatus.INTENTION, comment="一级状态",
    )
    secondary_status = Column(
        Enum(CaseSecondaryStatus), nullable=False,
        default=CaseSecondaryStatus.NEGOTIATING, comment="二级状态",
    )

    # 关联人员
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    salesperson_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="业务员")
    executor_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="执行人（立项后分配）")

    # 升级标记
    is_escalated = Column(Boolean, default=False, comment="是否处于升级处理")

    # 时间
    due_date = Column(DateTime, nullable=True, comment="预计完成日期")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    closed_at = Column(DateTime, nullable=True, comment="完成/关闭时间")

    # 关系
    customer = relationship("Customer", back_populates="cases")
    company = relationship("CustomerCompany", foreign_keys=[company_id])
    salesperson = relationship("User", foreign_keys=[salesperson_id])
    executor = relationship("User", foreign_keys=[executor_id])
    materials = relationship("CaseMaterial", back_populates="case", cascade="all, delete-orphan")
    contract = relationship("Contract", back_populates="case", uselist=False, cascade="all, delete-orphan")
    business_type_items = relationship("CaseBusinessType", back_populates="case", cascade="all, delete-orphan")
    status_logs = relationship("CaseStatusLog", back_populates="case", cascade="all, delete-orphan")
    workflow = relationship("CaseWorkflow", back_populates="case", uselist=False, cascade="all, delete-orphan")


# ── 案例资料记录 ──────────────────────────────────────

class CaseMaterial(Base):
    """案例资料发送/收取记录"""
    __tablename__ = "case_materials"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    material_name = Column(String(200), nullable=False, comment="资料名称")
    material_type = Column(String(50), nullable=True, comment="资料类型：send/receive")
    description = Column(Text, nullable=True, comment="说明")
    file_path = Column(String(500), nullable=True, comment="文件路径（相对路径）")
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="操作人")
    note = Column(Text, nullable=True, comment="备注")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    case = relationship("BizCase", back_populates="materials")
    operator = relationship("User", foreign_keys=[operator_id])


# ── 签约付款记录 ──────────────────────────────────────

class Contract(Base):
    """签约付款信息（一案一合同）"""
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), unique=True, nullable=False)
    contract_no = Column(String(100), nullable=True, comment="合同编号")
    contract_amount = Column(Float, nullable=True, comment="合同金额")
    paid_amount = Column(Float, default=0, comment="已付金额")
    payment_method = Column(String(50), nullable=True, comment="付款方式")
    payment_status = Column(
        String(20), nullable=True, default="unpaid",
        comment="付款状态：unpaid/partial/paid",
    )
    contract_signed_at = Column(DateTime, nullable=True, comment="签约时间")
    payment_confirmed_at = Column(DateTime, nullable=True, comment="付款确认时间")
    note = Column(Text, nullable=True, comment="备注")

    case = relationship("BizCase", back_populates="contract")
