"""初始化数据库 & 插入种子数据"""

import sys
import os

# 让脚本能找到 app 包
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import engine, Base, SessionLocal
from app.core.security import hash_password
from app.models.user import User, UserRole, RoleEnum, Permission
from app.models.flow import BusinessType
import app.models.customer  # noqa
import app.models.order  # noqa
import app.models.escalation  # noqa
import app.models.knowledge  # noqa


def init_db():
    """创建所有表"""
    Base.metadata.create_all(bind=engine)
    print("✅ 数据库表已创建")


def seed_data():
    """插入种子数据：默认管理员 + 权限配置 + 业务类型"""
    db = SessionLocal()

    # 检查是否已有管理员
    if db.query(User).filter(User.username == "admin").first():
        print("ℹ️  管理员账号已存在，跳过")
        db.close()
        return

    # 创建管理员
    admin = User(
        username="admin",
        hashed_password=hash_password("admin123"),
        real_name="系统管理员",
        phone="",
    )
    db.add(admin)
    db.flush()
    db.add(UserRole(user_id=admin.id, role=RoleEnum.MANAGER))

    # 插入默认权限配置
    default_permissions = [
        # 业务员权限
        Permission(role=RoleEnum.SALESPERSON, resource="customers", action="create", scope="own"),
        Permission(role=RoleEnum.SALESPERSON, resource="customers", action="read", scope="own"),
        Permission(role=RoleEnum.SALESPERSON, resource="customers", action="update", scope="own"),
        Permission(role=RoleEnum.SALESPERSON, resource="orders", action="create", scope="own"),
        Permission(role=RoleEnum.SALESPERSON, resource="orders", action="read", scope="own"),
        Permission(role=RoleEnum.SALESPERSON, resource="orders", action="update", scope="own"),
        # 管理者权限
        Permission(role=RoleEnum.MANAGER, resource="customers", action="read", scope="all"),
        Permission(role=RoleEnum.MANAGER, resource="orders", action="read", scope="all"),
        Permission(role=RoleEnum.MANAGER, resource="orders", action="update", scope="all"),
        Permission(role=RoleEnum.MANAGER, resource="users", action="read", scope="all"),
        Permission(role=RoleEnum.MANAGER, resource="users", action="update", scope="all"),
        # 执行人权限
        Permission(role=RoleEnum.EXECUTOR, resource="orders", action="read", scope="own"),
        Permission(role=RoleEnum.EXECUTOR, resource="flow_instances", action="read", scope="own"),
        Permission(role=RoleEnum.EXECUTOR, resource="flow_instances", action="update", scope="own"),
        # 客户权限
        Permission(role=RoleEnum.CUSTOMER, resource="orders", action="read", scope="own"),
    ]
    db.add_all(default_permissions)

    # ── 预置业务类型（一级大类 + 二级业务） ──────────────

    # 一级大类
    cat_finance = BusinessType(code="finance", name="财税", description="财务税务相关业务")
    cat_business = BusinessType(code="business", name="工商", description="工商登记相关业务")
    cat_public = BusinessType(code="public_service", name="公共", description="社保公积金等公共事务")
    db.add_all([cat_finance, cat_business, cat_public])
    db.flush()

    # 二级业务类型
    sub_types = [
        # 财税
        BusinessType(code="bookkeeping", name="代理记账", parent_id=cat_finance.id),
        BusinessType(code="tax_filing", name="报税", parent_id=cat_finance.id),
        BusinessType(code="finance_annual", name="年检", parent_id=cat_finance.id, description="财税年检、汇算清缴"),
        BusinessType(code="individual_tax", name="个税", parent_id=cat_finance.id),
        # 工商
        BusinessType(code="new_company", name="新建公司", parent_id=cat_business.id),
        BusinessType(code="company_change", name="公司变更", parent_id=cat_business.id),
        BusinessType(code="business_annual", name="年检", parent_id=cat_business.id, description="工商年报、经营异常处理"),
        BusinessType(code="company_cancel", name="注销", parent_id=cat_business.id),
        # 公共
        BusinessType(code="social_insurance", name="社保", parent_id=cat_public.id),
        BusinessType(code="housing_fund", name="公积金", parent_id=cat_public.id),
        BusinessType(code="residence_permit", name="落户", parent_id=cat_public.id),
    ]
    db.add_all(sub_types)

    db.commit()
    db.close()
    print("✅ 种子数据已插入（管理员：admin / admin123）")
    print("✅ 预置业务类型：财税(4)、工商(4)、公共(3)")


if __name__ == "__main__":
    init_db()
    seed_data()

