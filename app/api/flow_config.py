"""流程配置 API — 业务领域、业务类型 & 流程模板 CRUD"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, RoleChecker
from app.models.user import User
from app.models.flow import Domain, BusinessType, WorkflowTemplate, WorkflowTemplateStep
from app.schemas.flow import (
    DomainCreate, DomainUpdate, DomainOut,
    BusinessTypeCreate, BusinessTypeUpdate, BusinessTypeOut,
    WorkflowTemplateCreate, WorkflowTemplateOut, WorkflowTemplateStepOut,
)

router = APIRouter(tags=["流程配置"])


# ── 辅助函数 ──────────────────────────────────────────

def _bt_to_out(t: BusinessType) -> BusinessTypeOut:
    """将 BusinessType ORM 转为输出 schema，含领域信息"""
    d = t.domain_ref
    return BusinessTypeOut(
        id=t.id, code=t.code, name=t.name,
        parent_id=t.parent_id, description=t.description,
        domain_id=t.domain_id,
        domain_name=d.name if d else None,
        domain_icon=d.icon if d else None,
        domain_color=d.color if d else None,
        is_active=t.is_active, created_at=t.created_at,
    )


# ── 业务领域 CRUD ─────────────────────────────────────

@router.get("/domains", response_model=list[DomainOut])
def list_domains(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """领域列表"""
    domains = db.query(Domain).filter(Domain.is_active == True).order_by(Domain.sort_order).all()
    return [DomainOut.model_validate(d) for d in domains]


@router.post(
    "/domains", response_model=DomainOut,
    status_code=201, dependencies=[Depends(RoleChecker(["manager"]))],
)
def create_domain(body: DomainCreate, db: Session = Depends(get_db)):
    """新建领域（仅管理者）"""
    if db.query(Domain).filter(Domain.code == body.code).first():
        raise HTTPException(status_code=409, detail=f"领域标识 '{body.code}' 已存在")
    d = Domain(code=body.code, name=body.name, icon=body.icon, color=body.color, sort_order=body.sort_order)
    db.add(d)
    db.commit()
    db.refresh(d)
    return DomainOut.model_validate(d)


@router.put(
    "/domains/{domain_id}", response_model=DomainOut,
    dependencies=[Depends(RoleChecker(["manager"]))],
)
def update_domain(domain_id: int, body: DomainUpdate, db: Session = Depends(get_db)):
    """编辑领域（仅管理者）"""
    d = db.query(Domain).filter(Domain.id == domain_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="领域不存在")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(d, field, value)
    db.commit()
    db.refresh(d)
    return DomainOut.model_validate(d)


@router.delete(
    "/domains/{domain_id}", status_code=204,
    dependencies=[Depends(RoleChecker(["manager"]))],
)
def delete_domain(domain_id: int, db: Session = Depends(get_db)):
    """软删除领域（仅管理者）"""
    d = db.query(Domain).filter(Domain.id == domain_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="领域不存在")
    # 检查是否有业务类型关联
    linked = db.query(BusinessType).filter(
        BusinessType.domain_id == domain_id, BusinessType.is_active == True
    ).count()
    if linked > 0:
        raise HTTPException(status_code=400, detail=f"该领域下仍有 {linked} 个业务类型，请先取消关联")
    d.is_active = False
    db.commit()


# ── 业务类型 CRUD ─────────────────────────────────────

@router.get("/business-types", response_model=list[BusinessTypeOut])
def list_business_types(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """业务类型列表（树形）"""
    types = db.query(BusinessType).filter(BusinessType.is_active == True).all()
    return [_bt_to_out(t) for t in types]


@router.post(
    "/business-types", response_model=BusinessTypeOut,
    status_code=201, dependencies=[Depends(RoleChecker(["manager"]))],
)
def create_business_type(body: BusinessTypeCreate, db: Session = Depends(get_db)):
    """新建业务类型（仅管理者）"""
    existing = db.query(BusinessType).filter(BusinessType.code == body.code).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"业务类型标识 '{body.code}' 已存在")

    if body.parent_id is not None:
        parent = db.query(BusinessType).filter(BusinessType.id == body.parent_id).first()
        if not parent:
            raise HTTPException(status_code=404, detail="上级业务类型不存在")

    bt = BusinessType(
        code=body.code,
        name=body.name,
        parent_id=body.parent_id,
        description=body.description,
        domain_id=body.domain_id,
    )
    db.add(bt)
    db.commit()
    db.refresh(bt)
    return _bt_to_out(bt)


@router.put(
    "/business-types/{type_id}", response_model=BusinessTypeOut,
    dependencies=[Depends(RoleChecker(["manager"]))],
)
def update_business_type(type_id: int, body: BusinessTypeUpdate, db: Session = Depends(get_db)):
    """编辑业务类型（仅管理者）"""
    bt = db.query(BusinessType).filter(BusinessType.id == type_id).first()
    if not bt:
        raise HTTPException(status_code=404, detail="业务类型不存在")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(bt, field, value)
    db.commit()
    db.refresh(bt)
    return _bt_to_out(bt)


@router.delete(
    "/business-types/{type_id}", status_code=204,
    dependencies=[Depends(RoleChecker(["manager"]))],
)
def delete_business_type(type_id: int, db: Session = Depends(get_db)):
    """软删除业务类型及其子类型（仅管理者）"""
    bt = db.query(BusinessType).filter(BusinessType.id == type_id).first()
    if not bt:
        raise HTTPException(status_code=404, detail="业务类型不存在")

    # 同时软删除所有子类型
    children = db.query(BusinessType).filter(BusinessType.parent_id == type_id).all()
    for child in children:
        child.is_active = False
    bt.is_active = False
    db.commit()


# ── 流程模板 CRUD ─────────────────────────────────────

@router.get("/workflow-templates", response_model=list[WorkflowTemplateOut])
def list_templates(
    business_type_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """查询流程模板列表"""
    query = db.query(WorkflowTemplate).filter(WorkflowTemplate.is_active == True)
    if business_type_id:
        query = query.filter(WorkflowTemplate.business_type_id == business_type_id)
    templates = query.all()
    return [_template_to_out(t) for t in templates]


@router.get("/workflow-templates/{template_id}", response_model=WorkflowTemplateOut)
def get_template(template_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """流程模板详情"""
    template = db.query(WorkflowTemplate).filter(WorkflowTemplate.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="流程模板不存在")
    return _template_to_out(template)


@router.post(
    "/workflow-templates", response_model=WorkflowTemplateOut,
    status_code=201, dependencies=[Depends(RoleChecker(["manager"]))],
)
def create_template(body: WorkflowTemplateCreate, db: Session = Depends(get_db)):
    """新建流程模板（含步骤，仅管理者）"""
    bt = db.query(BusinessType).filter(BusinessType.id == body.business_type_id).first()
    if not bt:
        raise HTTPException(status_code=404, detail="业务类型不存在")

    template = WorkflowTemplate(
        business_type_id=body.business_type_id,
        name=body.name,
        description=body.description,
    )
    db.add(template)
    db.flush()

    for step_data in body.steps:
        db.add(WorkflowTemplateStep(
            template_id=template.id,
            step_no=step_data.step_no,
            step_name=step_data.step_name,
            description=step_data.description,
            need_customer_confirm=step_data.need_customer_confirm,
            required_materials=step_data.required_materials,
            expected_hours=step_data.expected_hours,
        ))

    db.commit()
    db.refresh(template)
    return _template_to_out(template)


@router.delete(
    "/workflow-templates/{template_id}", status_code=204,
    dependencies=[Depends(RoleChecker(["manager"]))],
)
def delete_template(template_id: int, db: Session = Depends(get_db)):
    """软删除流程模板（仅管理者）"""
    template = db.query(WorkflowTemplate).filter(WorkflowTemplate.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="流程模板不存在")
    template.is_active = False
    db.commit()


def _template_to_out(t: WorkflowTemplate) -> WorkflowTemplateOut:
    return WorkflowTemplateOut(
        id=t.id, business_type_id=t.business_type_id,
        name=t.name, description=t.description, is_active=t.is_active,
        steps=[WorkflowTemplateStepOut.model_validate(s) for s in t.steps],
        created_at=t.created_at,
    )
