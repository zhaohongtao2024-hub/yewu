"""客户管理 Pydantic Schema"""

from datetime import datetime
from pydantic import BaseModel, Field


# ── 客户 ──────────────────────────────────────────────

class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    phone: str | None = None
    email: str | None = None
    wechat: str | None = None
    address: str | None = None
    note: str | None = None


class CustomerUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    wechat: str | None = None
    address: str | None = None
    note: str | None = None
    is_active: bool | None = None


class CustomerOut(BaseModel):
    id: int
    user_id: int | None = None
    name: str
    phone: str | None = None
    email: str | None = None
    wechat: str | None = None
    address: str | None = None
    note: str | None = None
    salesperson_id: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class CustomerDetail(CustomerOut):
    """包含子集合的客户详情"""
    companies: list["CompanyOut"] = []
    contacts: list["ContactOut"] = []


# ── 客户关联公司 ──────────────────────────────────────

class CompanyCreate(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=200)
    unified_credit_code: str | None = None
    registered_address: str | None = None
    registered_capital: str | None = None
    business_scope: str | None = None
    business_license_expiry: str | None = None
    legal_person_name: str | None = None
    legal_person_id_no: str | None = None
    legal_person_id_expiry: str | None = None
    legal_person_phone: str | None = None


class CompanyUpdate(BaseModel):
    company_name: str | None = None
    unified_credit_code: str | None = None
    registered_address: str | None = None
    registered_capital: str | None = None
    business_scope: str | None = None
    business_license_expiry: str | None = None
    legal_person_name: str | None = None
    legal_person_id_no: str | None = None
    legal_person_id_expiry: str | None = None
    legal_person_phone: str | None = None
    is_active: bool | None = None


class CompanyOut(BaseModel):
    id: int
    customer_id: int
    company_name: str
    unified_credit_code: str | None = None
    registered_address: str | None = None
    registered_capital: str | None = None
    business_scope: str | None = None
    business_license_img: str | None = None
    business_license_expiry: str | None = None
    legal_person_name: str | None = None
    legal_person_id_no: str | None = None
    legal_person_id_img_front: str | None = None
    legal_person_id_img_back: str | None = None
    legal_person_id_expiry: str | None = None
    legal_person_phone: str | None = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 公司股东 ──────────────────────────────────────────

class ShareholderCreate(BaseModel):
    shareholder_type: str = Field(default="natural", pattern=r"^(natural|company)$")
    name: str = Field(..., min_length=1, max_length=100)
    id_no: str | None = None
    phone: str | None = None
    email: str | None = None
    shareholding_ratio: float | None = None
    is_legal_person: bool = False
    is_supervisor: bool = False
    is_executive_director: bool = False
    sort_order: int = 0
    note: str | None = None


class ShareholderUpdate(BaseModel):
    shareholder_type: str | None = None
    name: str | None = None
    id_no: str | None = None
    phone: str | None = None
    email: str | None = None
    shareholding_ratio: float | None = None
    is_legal_person: bool | None = None
    is_supervisor: bool | None = None
    is_executive_director: bool | None = None
    sort_order: int | None = None
    note: str | None = None


class ShareholderOut(BaseModel):
    id: int
    company_id: int
    shareholder_type: str
    name: str
    id_no: str | None = None
    id_img_front: str | None = None
    id_img_back: str | None = None
    id_expiry: str | None = None
    phone: str | None = None
    email: str | None = None
    shareholding_ratio: float | None = None
    is_legal_person: bool
    is_supervisor: bool
    is_executive_director: bool
    sort_order: int
    note: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 客户联系人 ────────────────────────────────────────

class ContactCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    phone: str | None = None
    email: str | None = None
    position: str | None = None
    is_primary: bool = False


class ContactUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    position: str | None = None
    is_primary: bool | None = None


class ContactOut(BaseModel):
    id: int
    customer_id: int
    name: str
    phone: str | None = None
    email: str | None = None
    position: str | None = None
    is_primary: bool

    model_config = {"from_attributes": True}


# 解决循环引用
CustomerDetail.model_rebuild()
