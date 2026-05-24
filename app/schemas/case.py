"""业务案例 Pydantic Schema（原 order.py）"""

from datetime import datetime
from pydantic import BaseModel, Field


# ── 案例创建 ──────────────────────────────────────────

class CaseCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    customer_id: int
    company_id: int | None = None
    is_new_company: bool = False
    business_type_ids: list[int] = Field(default_factory=list, description="关联的业务类型ID列表")


# ── 案例更新 ──────────────────────────────────────────

class CaseUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    company_id: int | None = None
    executor_id: int | None = None
    due_date: datetime | None = None


# ── 案例输出 ──────────────────────────────────────────

class CaseOut(BaseModel):
    id: int
    case_no: str
    title: str
    description: str | None = None
    company_id: int | None = None
    is_new_company: bool
    primary_status: str
    secondary_status: str
    customer_id: int
    salesperson_id: int
    executor_id: int | None = None
    is_escalated: bool
    due_date: datetime | None = None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None

    model_config = {"from_attributes": True}


# ── 案例列表项 ────────────────────────────────────────

class CaseListItem(BaseModel):
    id: int
    case_no: str
    title: str
    primary_status: str
    secondary_status: str
    customer_id: int
    customer_name: str | None = None
    salesperson_id: int
    executor_id: int | None = None
    is_escalated: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 状态推进 ──────────────────────────────────────────

class CaseStatusAction(BaseModel):
    """状态推进请求"""
    action: str = Field(..., description="状态操作动作")
    note: str | None = None


# ── 资料记录 ──────────────────────────────────────────

class MaterialCreate(BaseModel):
    material_name: str = Field(..., min_length=1, max_length=200)
    material_type: str = Field(default="send", pattern=r"^(send|receive)$")
    description: str | None = None
    note: str | None = None


class MaterialOut(BaseModel):
    id: int
    case_id: int
    material_name: str
    material_type: str | None = None
    description: str | None = None
    file_path: str | None = None
    operator_id: int
    note: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 签约付款 ──────────────────────────────────────────

class ContractCreate(BaseModel):
    contract_no: str | None = None
    contract_amount: float | None = None
    paid_amount: float = 0
    payment_method: str | None = None
    note: str | None = None


class ContractUpdate(BaseModel):
    contract_no: str | None = None
    contract_amount: float | None = None
    paid_amount: float | None = None
    payment_method: str | None = None
    payment_status: str | None = Field(default=None, pattern=r"^(unpaid|partial|paid)$")
    note: str | None = None


class ContractOut(BaseModel):
    id: int
    case_id: int
    contract_no: str | None = None
    contract_amount: float | None = None
    paid_amount: float
    payment_method: str | None = None
    payment_status: str | None = None
    contract_signed_at: datetime | None = None
    payment_confirmed_at: datetime | None = None
    note: str | None = None

    model_config = {"from_attributes": True}
