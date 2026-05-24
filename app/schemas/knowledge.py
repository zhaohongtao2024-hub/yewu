"""知识库 Pydantic Schema"""

from datetime import datetime
from pydantic import BaseModel, Field


class KnowledgeCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    category: str | None = None
    business_type_code: str | None = None
    flow_step_name: str | None = None


class KnowledgeUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    category: str | None = None
    business_type_code: str | None = None
    flow_step_name: str | None = None


class KnowledgeOut(BaseModel):
    id: int
    title: str
    content: str
    category: str | None = None
    business_type_code: str | None = None
    flow_step_name: str | None = None
    is_active: bool
    created_by: int | None = None
    author_name: str | None = None
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class KnowledgeBrief(BaseModel):
    """列表简要"""
    id: int
    title: str
    category: str | None = None
    business_type_code: str | None = None
    flow_step_name: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
