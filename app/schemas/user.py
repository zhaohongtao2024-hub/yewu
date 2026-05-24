"""用户与认证 Pydantic Schema"""

from datetime import datetime
from pydantic import BaseModel, Field


# ── 认证 ──────────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6)


# ── 用户创建（管理员操作）──────────────────────────────

class UserCreate(BaseModel):
    """管理员创建员工账号"""
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6)
    display_name: str = Field(..., min_length=1, max_length=50)
    phone: str | None = None
    email: str | None = None
    roles: list[str] = Field(default_factory=lambda: ["salesperson"])


# ── 用户输出 ──────────────────────────────────────────

class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    phone: str | None = None
    email: str | None = None
    is_active: bool
    roles: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 用户更新 ──────────────────────────────────────────

class UserUpdate(BaseModel):
    display_name: str | None = None
    phone: str | None = None
    email: str | None = None
    is_active: bool | None = None


# ── 密码修改 ──────────────────────────────────────────

class PasswordChange(BaseModel):
    old_password: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=6)


# ── 角色分配 ──────────────────────────────────────────

class RoleAssign(BaseModel):
    roles: list[str] = Field(..., min_length=1)
