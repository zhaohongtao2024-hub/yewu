"""客户管理 API"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, RoleChecker
from app.core.security import hash_password
from app.models.user import User, UserRole, RoleEnum
from app.models.customer import Customer, CustomerCompany, CustomerShareholder, CustomerContact
from app.schemas.customer import (
    CustomerCreate, CustomerUpdate, CustomerOut, CustomerDetail,
    CompanyCreate, CompanyUpdate, CompanyOut,
    ShareholderCreate, ShareholderUpdate, ShareholderOut,
    ContactCreate, ContactUpdate, ContactOut,
)

router = APIRouter(prefix="/customers", tags=["客户管理"])


def _auto_create_customer_account(db: Session, phone: str, display_name: str) -> int | None:
    """创建客户时自动创建系统账号：username=手机号，密码=手机号后六位"""
    if not phone or len(phone) < 6:
        return None

    # 检查手机号是否已被注册
    existing = db.query(User).filter(User.username == phone).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"手机号 {phone} 已被注册")

    user = User(
        username=phone,
        password_hash=hash_password(phone[-6:]),
        display_name=display_name,
        phone=phone,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role=RoleEnum.CUSTOMER))
    return user.id


# ── 客户 CRUD ─────────────────────────────────────────

@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    body: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """新建客户（业务员 & 管理者）。填写手机号时自动创建系统账号"""
    sp_id = current_user.id

    # 自动创建客户系统账号
    user_id = _auto_create_customer_account(db, body.phone, body.name) if body.phone else None

    customer = Customer(
        user_id=user_id,
        name=body.name,
        phone=body.phone,
        email=body.email,
        wechat=body.wechat,
        address=body.address,
        note=body.note,
        salesperson_id=sp_id,
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return CustomerOut.model_validate(customer)


@router.get("", response_model=list[CustomerOut])
def list_customers(
    keyword: str = Query(default=None, description="搜索关键字"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """客户列表（业务员仅看自己的，管理者看全部）"""
    query = db.query(Customer).filter(Customer.is_active == True)

    if "manager" not in current_user.role_names:
        query = query.filter(Customer.salesperson_id == current_user.id)

    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            (Customer.name.ilike(like)) | (Customer.phone.ilike(like))
        )

    customers = query.order_by(Customer.created_at.desc()).all()
    return [CustomerOut.model_validate(c) for c in customers]


@router.get("/{customer_id}", response_model=CustomerDetail)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """客户详情（含公司和联系人）"""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")

    if "manager" not in current_user.role_names and customer.salesperson_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权查看此客户")

    return CustomerDetail(
        **CustomerOut.model_validate(customer).model_dump(),
        companies=[CompanyOut.model_validate(c) for c in customer.companies if c.is_active],
        contacts=[ContactOut.model_validate(ct) for ct in customer.contacts],
    )


@router.put("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    body: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """编辑客户"""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")

    if "manager" not in current_user.role_names and customer.salesperson_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权编辑此客户")

    update_data = body.model_dump(exclude_unset=True)

    # 补充手机号时自动创建账号
    new_phone = update_data.get("phone")
    if new_phone and not customer.user_id:
        user_id = _auto_create_customer_account(db, new_phone, customer.name)
        if user_id:
            customer.user_id = user_id

    for field, value in update_data.items():
        setattr(customer, field, value)

    db.commit()
    db.refresh(customer)
    return CustomerOut.model_validate(customer)


@router.delete("/{customer_id}", status_code=204)
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """软删除客户"""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")

    if "manager" not in current_user.role_names and customer.salesperson_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权删除此客户")

    customer.is_active = False
    db.commit()


# ── 客户关联公司 ──────────────────────────────────────

@router.get("/{customer_id}/companies", response_model=list[CompanyOut])
def list_companies(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取客户关联的所有公司"""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")
    companies = db.query(CustomerCompany).filter(
        CustomerCompany.customer_id == customer_id,
        CustomerCompany.is_active == True,
    ).order_by(CustomerCompany.created_at.desc()).all()
    return [CompanyOut.model_validate(c) for c in companies]


@router.post("/{customer_id}/companies", response_model=CompanyOut, status_code=201)
def add_company(
    customer_id: int,
    body: CompanyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """为客户添加关联公司"""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")

    company = CustomerCompany(customer_id=customer_id, **body.model_dump())
    db.add(company)
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)


@router.put("/companies/{company_id}", response_model=CompanyOut)
def update_company(
    company_id: int,
    body: CompanyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """编辑公司信息"""
    company = db.query(CustomerCompany).filter(CustomerCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="公司不存在")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(company, field, value)
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)


# ── 公司股东 ──────────────────────────────────────────

@router.get("/companies/{company_id}/shareholders", response_model=list[ShareholderOut])
def list_shareholders(
    company_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取公司股东列表"""
    shareholders = db.query(CustomerShareholder).filter(
        CustomerShareholder.company_id == company_id
    ).order_by(CustomerShareholder.sort_order).all()
    return [ShareholderOut.model_validate(s) for s in shareholders]


@router.post("/companies/{company_id}/shareholders", response_model=ShareholderOut, status_code=201)
def add_shareholder(
    company_id: int,
    body: ShareholderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """添加股东"""
    company = db.query(CustomerCompany).filter(CustomerCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="公司不存在")

    # 法人代表唯一校验
    if body.is_legal_person:
        existing_lp = db.query(CustomerShareholder).filter(
            CustomerShareholder.company_id == company_id,
            CustomerShareholder.is_legal_person == True,
        ).first()
        if existing_lp:
            raise HTTPException(status_code=400, detail="该公司已有法人代表，请先取消原法人代表标记")

    shareholder = CustomerShareholder(company_id=company_id, **body.model_dump())
    db.add(shareholder)
    db.commit()
    db.refresh(shareholder)
    return ShareholderOut.model_validate(shareholder)


@router.put("/shareholders/{shareholder_id}", response_model=ShareholderOut)
def update_shareholder(
    shareholder_id: int,
    body: ShareholderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """编辑股东信息"""
    shareholder = db.query(CustomerShareholder).filter(CustomerShareholder.id == shareholder_id).first()
    if not shareholder:
        raise HTTPException(status_code=404, detail="股东不存在")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(shareholder, field, value)
    db.commit()
    db.refresh(shareholder)
    return ShareholderOut.model_validate(shareholder)


@router.delete("/shareholders/{shareholder_id}", status_code=204)
def delete_shareholder(
    shareholder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除股东"""
    shareholder = db.query(CustomerShareholder).filter(CustomerShareholder.id == shareholder_id).first()
    if not shareholder:
        raise HTTPException(status_code=404, detail="股东不存在")
    db.delete(shareholder)
    db.commit()


# ── 客户联系人 ────────────────────────────────────────

@router.post("/{customer_id}/contacts", response_model=ContactOut, status_code=201)
def add_contact(
    customer_id: int,
    body: ContactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """为客户添加联系人"""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")

    # 主联系人唯一校验
    if body.is_primary:
        db.query(CustomerContact).filter(
            CustomerContact.customer_id == customer_id,
            CustomerContact.is_primary == True,
        ).update({"is_primary": False})

    contact = CustomerContact(customer_id=customer_id, **body.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return ContactOut.model_validate(contact)


@router.put("/contacts/{contact_id}", response_model=ContactOut)
def update_contact(
    contact_id: int,
    body: ContactUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """编辑联系人"""
    contact = db.query(CustomerContact).filter(CustomerContact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="联系人不存在")

    # 主联系人唯一校验
    if body.is_primary:
        db.query(CustomerContact).filter(
            CustomerContact.customer_id == contact.customer_id,
            CustomerContact.is_primary == True,
            CustomerContact.id != contact_id,
        ).update({"is_primary": False})

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(contact, field, value)
    db.commit()
    db.refresh(contact)
    return ContactOut.model_validate(contact)


@router.delete("/contacts/{contact_id}", status_code=204)
def delete_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除联系人"""
    contact = db.query(CustomerContact).filter(CustomerContact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="联系人不存在")
    db.delete(contact)
    db.commit()
