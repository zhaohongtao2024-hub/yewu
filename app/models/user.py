"""用户与权限 ORM 模型"""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Text
)
from sqlalchemy.orm import relationship

from app.core.database import Base


# ── 角色枚举 ──────────────────────────────────────────

class RoleEnum(str, enum.Enum):
    """系统角色"""
    SALESPERSON = "salesperson"      # 业务员
    CUSTOMER = "customer"            # 客户
    MANAGER = "manager"              # 管理者
    EXECUTOR = "executor"            # 流程执行人


# ── 用户 ──────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True, comment="登录账号")
    password_hash = Column(String(128), nullable=False, comment="密码哈希(bcrypt)")
    display_name = Column(String(50), nullable=False, comment="显示名称")
    phone = Column(String(20), nullable=True, comment="手机号")
    email = Column(String(100), nullable=True, comment="邮箱")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # 关系
    roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")

    @property
    def role_names(self) -> list[str]:
        return [ur.role for ur in self.roles]


# ── 用户角色关联 ──────────────────────────────────────

class UserRole(Base):
    __tablename__ = "user_roles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, comment="角色标识")

    user = relationship("User", back_populates="roles")


# ── 权限定义（菜单/操作/数据权限配置表）───────────────

class Permission(Base):
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(Enum(RoleEnum), nullable=False, comment="所属角色")
    resource = Column(String(100), nullable=False, comment="资源标识，如 customers / cases")
    action = Column(String(50), nullable=False, comment="操作标识，如 create / read / update / delete")
    scope = Column(
        String(20), nullable=False, default="own",
        comment="数据范围：own=仅自己, all=全部",
    )
    description = Column(Text, nullable=True)
