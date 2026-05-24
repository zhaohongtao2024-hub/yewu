"""升级处理 Pydantic Schema"""

from datetime import datetime
from pydantic import BaseModel, Field


class EscalateRequest(BaseModel):
    """发起升级"""
    reason: str = Field(..., min_length=1, description="升级原因")


class ResolveRequest(BaseModel):
    """处理升级"""
    resolution: str = Field(..., min_length=1, description="处理意见")
    new_executor_id: int | None = Field(default=None, description="重新指派执行人 ID（可选）")
    restore_flow: bool = Field(default=True, description="是否恢复到中断节点")


class EscalationOut(BaseModel):
    id: int
    order_id: int
    initiated_by: int
    initiator_name: str | None = None
    reason: str
    interrupted_status: str
    interrupted_step: int | None = None
    status: str
    handler_id: int | None = None
    handler_name: str | None = None
    resolution: str | None = None
    new_executor_id: int | None = None
    new_executor_name: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None

    model_config = {"from_attributes": True}
