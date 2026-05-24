"""初始化数据脚本：插入角色数据、管理员账号、业务类型初始数据"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User, UserRole, RoleEnum, Permission
from app.models.customer import Customer, CustomerCompany, CustomerShareholder, CustomerContact  # noqa
from app.models.case import BizCase, CaseBusinessType, CaseMaterial, Contract  # noqa
from app.models.flow import BusinessType, WorkflowTemplate, WorkflowTemplateStep, CaseWorkflow, CaseWorkflowStep  # noqa
from app.models.escalation import Escalation  # noqa
from app.models.status_log import CaseStatusLog  # noqa
from app.models.notification import Notification  # noqa
import app.models.knowledge  # noqa


def init_admin(db):
    """创建管理员账号"""
    existing = db.query(User).filter(User.username == "admin").first()
    if existing:
        print("  管理员账号已存在，跳过")
        return

    admin = User(
        username="admin",
        password_hash=hash_password("admin123"),
        display_name="系统管理员",
        phone="13800000000",
        is_active=True,
    )
    db.add(admin)
    db.flush()

    # 分配管理者角色
    role = UserRole(user_id=admin.id, role=RoleEnum.MANAGER)
    db.add(role)
    print(f"  ✓ 创建管理员账号: admin / admin123 (ID={admin.id})")


def init_business_types(db):
    """初始化业务类型（二级分类）"""
    existing = db.query(BusinessType).count()
    if existing > 0:
        print(f"  业务类型已有 {existing} 条，跳过")
        return

    # 一级类型
    company_change = BusinessType(
        code="company_change", name="公司变更",
        parent_id=None, description="公司工商变更相关业务",
    )
    db.add(company_change)
    db.flush()

    # 二级类型
    subtypes = [
        ("legal_person_change", "法人变更", "变更公司法定代表人"),
        ("shareholder_change", "股权变更", "变更公司股东及持股比例"),
        ("address_change", "地址变更", "变更公司注册地址"),
        ("scope_change", "经营范围变更", "变更公司经营范围"),
        ("name_change", "公司名称变更", "变更公司名称"),
        ("capital_change", "注册资本变更", "变更公司注册资本"),
        ("supervisor_change", "监事变更", "变更公司监事"),
        ("director_change", "董事变更", "变更公司董事"),
    ]

    for code, name, desc in subtypes:
        bt = BusinessType(
            code=code, name=name, parent_id=company_change.id, description=desc,
        )
        db.add(bt)

    print(f"  ✓ 创建业务类型: 1个一级 + {len(subtypes)}个二级")


def init_permissions(db):
    """初始化权限配置"""
    existing = db.query(Permission).count()
    if existing > 0:
        print(f"  权限配置已有 {existing} 条，跳过")
        return

    permissions = [
        # 管理者 - 全部权限
        (RoleEnum.MANAGER, "customers", "create", "all"),
        (RoleEnum.MANAGER, "customers", "read", "all"),
        (RoleEnum.MANAGER, "customers", "update", "all"),
        (RoleEnum.MANAGER, "customers", "delete", "all"),
        (RoleEnum.MANAGER, "cases", "create", "all"),
        (RoleEnum.MANAGER, "cases", "read", "all"),
        (RoleEnum.MANAGER, "cases", "update", "all"),
        (RoleEnum.MANAGER, "cases", "delete", "all"),
        (RoleEnum.MANAGER, "workflows", "create", "all"),
        (RoleEnum.MANAGER, "workflows", "read", "all"),
        (RoleEnum.MANAGER, "workflows", "update", "all"),
        (RoleEnum.MANAGER, "escalations", "read", "all"),
        (RoleEnum.MANAGER, "escalations", "update", "all"),
        (RoleEnum.MANAGER, "users", "create", "all"),
        (RoleEnum.MANAGER, "users", "read", "all"),
        (RoleEnum.MANAGER, "users", "update", "all"),
        # 业务员 - 客户和案例（仅自己）
        (RoleEnum.SALESPERSON, "customers", "create", "own"),
        (RoleEnum.SALESPERSON, "customers", "read", "own"),
        (RoleEnum.SALESPERSON, "customers", "update", "own"),
        (RoleEnum.SALESPERSON, "cases", "create", "own"),
        (RoleEnum.SALESPERSON, "cases", "read", "own"),
        (RoleEnum.SALESPERSON, "cases", "update", "own"),
        (RoleEnum.SALESPERSON, "escalations", "create", "own"),
        # 执行人 - 案例和流程（仅分配给自己）
        (RoleEnum.EXECUTOR, "cases", "read", "own"),
        (RoleEnum.EXECUTOR, "workflows", "read", "own"),
        (RoleEnum.EXECUTOR, "workflows", "update", "own"),
        (RoleEnum.EXECUTOR, "escalations", "create", "own"),
        # 客户 - 门户只读 + 确认
        (RoleEnum.CUSTOMER, "cases", "read", "own"),
        (RoleEnum.CUSTOMER, "cases", "update", "own"),  # 确认操作
    ]

    for role, resource, action, scope in permissions:
        perm = Permission(role=role, resource=resource, action=action, scope=scope)
        db.add(perm)

    print(f"  ✓ 创建权限配置: {len(permissions)} 条")


def main():
    print("=" * 50)
    print("流程协同系统 - 初始化数据")
    print("=" * 50)

    # 确保所有表存在
    from app.core.database import engine, Base
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        init_admin(db)
        init_business_types(db)
        init_permissions(db)
        db.commit()
        print("\n✅ 初始化完成！")
    except Exception as e:
        db.rollback()
        print(f"\n❌ 初始化失败: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
