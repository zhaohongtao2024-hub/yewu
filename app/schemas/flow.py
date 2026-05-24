"""流程引擎 Pydantic Schema"""

from datetime import datetime
from pydantic import BaseModel, Field


# ── 业务领域 ──────────────────────────────────────────

class DomainCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=50)
    icon: str | None = None
    color: str | None = None
    sort_order: int = 0


class DomainUpdate(BaseModel):
    name: str | None = None
    icon: str | None = None
    color: str | None = None
    sort_order: int | None = None


class DomainOut(BaseModel):
    id: int
    code: str
    name: str
    icon: str | None = None
    color: str | None = None
    sort_order: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 业务类型 ──────────────────────────────────────────

class BusinessTypeCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    parent_id: int | None = None
    description: str | None = None
    domain_id: int | None = None


class BusinessTypeUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    domain_id: int | None = None


class BusinessTypeOut(BaseModel):
    id: int
    code: str
    name: str
    parent_id: int | None = None
    description: str | None = None
    domain_id: int | None = None
    domain_name: str | None = None
    domain_icon: str | None = None
    domain_color: str | None = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}

# ── 流程模板 ──────────────────────────────────────────

class WorkflowTemplateStepCreate(BaseModel):
    step_no: int = Field(..., ge=1)
    step_name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    need_customer_confirm: bool = False
    required_materials: str | None = None
    expected_hours: int | None = None


class WorkflowTemplateStepOut(BaseModel):
    id: int
    template_id: int
    step_no: int
    step_name: str
    description: str | None = None
    need_customer_confirm: bool
    required_materials: str | None = None
    expected_hours: int | None = None

    model_config = {"from_attributes": True}


class WorkflowTemplateCreate(BaseModel):
    business_type_id: int
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    steps: list[WorkflowTemplateStepCreate] = Field(default_factory=list)


class WorkflowTemplateOut(BaseModel):
    id: int
    business_type_id: int
    name: str
    description: str | None = None
    is_active: bool
    steps: list[WorkflowTemplateStepOut] = []
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 流程实例 ──────────────────────────────────────────

class WorkflowStartRequest(BaseModel):
    """启动流程"""
    template_id: int
    executor_id: int


class CaseWorkflowOut(BaseModel):
    id: int
    case_id: int
    template_id: int
    total_steps: int
    current_step: int
    status: str
    executor_id: int | None = None
    started_at: datetime
    completed_at: datetime | None = None
    steps: list["CaseWorkflowStepOut"] = []

    model_config = {"from_attributes": True}


# ── 步骤操作 ──────────────────────────────────────────

class StepSubmitRequest(BaseModel):
    """提交当前步骤"""
    result: str | None = None


class StepRollbackRequest(BaseModel):
    """退回步骤"""
    reason: str = Field(..., min_length=1)


class CustomerConfirmRequest(BaseModel):
    """客户确认/退回"""
    confirmed: bool
    feedback: str | None = None


class CaseWorkflowStepOut(BaseModel):
    id: int
    case_workflow_id: int
    template_step_id: int
    step_no: int
    step_name: str
    status: str
    executor_id: int | None = None
    result: str | None = None
    customer_confirmed: bool | None = None
    customer_feedback: str | None = None
    started_at: datetime | None = None
    submitted_at: datetime | None = None
    confirmed_at: datetime | None = None

    model_config = {"from_attributes": True}


# 解决前向引用
CaseWorkflowOut.model_rebuild()
