"""客户管理 ORM 模型"""

from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float
)
from sqlalchemy.orm import relationship

from app.core.database import Base


# ── 客户（联系人/自然人）──────────────────────────────

class Customer(Base):
    """客户信息（定位：联系人/自然人，公司信息移至 customer_companies）"""
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer, ForeignKey("users.id"), nullable=True, unique=True,
        comment="关联的用户账号ID（客户角色，自动创建）",
    )
    name = Column(String(100), nullable=False, comment="客户姓名")
    phone = Column(String(20), nullable=True, comment="主联系电话")
    email = Column(String(100), nullable=True, comment="联系邮箱")
    wechat = Column(String(50), nullable=True, comment="微信号")
    address = Column(String(300), nullable=True, comment="地址")
    note = Column(Text, nullable=True, comment="备注")
    salesperson_id = Column(
        Integer, ForeignKey("users.id"), nullable=False,
        comment="归属业务员 ID",
    )
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # 关系
    user = relationship("User", foreign_keys=[user_id])
    salesperson = relationship("User", foreign_keys=[salesperson_id])
    contacts = relationship("CustomerContact", back_populates="customer", cascade="all, delete-orphan")
    companies = relationship("CustomerCompany", back_populates="customer", cascade="all, delete-orphan")
    cases = relationship("BizCase", back_populates="customer")


# ── 客户关联公司 ──────────────────────────────────────

class CustomerCompany(Base):
    """客户关联公司（一个客户可关联多家公司）"""
    __tablename__ = "customer_companies"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    company_name = Column(String(200), nullable=False, comment="公司名称")
    unified_credit_code = Column(String(50), nullable=True, comment="统一社会信用代码(18位)")
    registered_address = Column(String(300), nullable=True, comment="注册地址")
    registered_capital = Column(String(100), nullable=True, comment="注册资本")
    business_scope = Column(Text, nullable=True, comment="经营范围")
    business_license_img = Column(String(500), nullable=True, comment="营业执照照片路径")
    business_license_expiry = Column(String(50), nullable=True, comment="营业执照有效期")
    # 法人信息
    legal_person_name = Column(String(50), nullable=True, comment="法人代表姓名")
    legal_person_id_no = Column(String(30), nullable=True, comment="法人身份证号")
    legal_person_id_img_front = Column(String(500), nullable=True, comment="法人身份证正面照片路径")
    legal_person_id_img_back = Column(String(500), nullable=True, comment="法人身份证背面照片路径")
    legal_person_id_expiry = Column(String(50), nullable=True, comment="法人身份证有效期")
    legal_person_phone = Column(String(20), nullable=True, comment="法人联系电话")

    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # 关系
    customer = relationship("Customer", back_populates="companies")
    shareholders = relationship("CustomerShareholder", back_populates="company", cascade="all, delete-orphan")


# ── 公司股东 ──────────────────────────────────────────

class CustomerShareholder(Base):
    """公司股东（自然人或企业股东）"""
    __tablename__ = "customer_shareholders"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("customer_companies.id", ondelete="CASCADE"), nullable=False)
    shareholder_type = Column(
        String(20), nullable=False, default="natural",
        comment="natural(自然人) / company(企业股东)",
    )
    name = Column(String(100), nullable=False, comment="股东姓名/企业名称")
    id_no = Column(String(50), nullable=True, comment="身份证号/统一社会信用代码")
    id_img_front = Column(String(500), nullable=True, comment="身份证正面照片路径")
    id_img_back = Column(String(500), nullable=True, comment="身份证背面照片路径")
    id_expiry = Column(String(50), nullable=True, comment="身份证有效期")
    phone = Column(String(20), nullable=True, comment="联系电话")
    email = Column(String(100), nullable=True, comment="联系邮箱")
    shareholding_ratio = Column(Float, nullable=True, comment="持股比例(如51.0=51%)")
    is_legal_person = Column(Boolean, default=False, comment="是否为法人代表")
    is_supervisor = Column(Boolean, default=False, comment="是否为监事")
    is_executive_director = Column(Boolean, default=False, comment="是否为执行董事")
    sort_order = Column(Integer, default=0, comment="排序")
    note = Column(Text, nullable=True, comment="备注")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # 关系
    company = relationship("CustomerCompany", back_populates="shareholders")


# ── 客户联系人 ────────────────────────────────────────

class CustomerContact(Base):
    """客户联系人"""
    __tablename__ = "customer_contacts"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(50), nullable=False, comment="联系人姓名")
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    position = Column(String(50), nullable=True, comment="职位")
    is_primary = Column(Boolean, default=False, comment="是否主联系人")

    customer = relationship("Customer", back_populates="contacts")
