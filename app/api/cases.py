"""业务案例管理 API（原 orders.py）"""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.customer import Customer, CustomerCompany
from app.models.case import (
    BizCase, CaseBusinessType, CaseMaterial, Contract,
    CasePrimaryStatus, CaseSecondaryStatus, get_primary_status,
)
from app.models.status_log import CaseStatusLog
from app.models.flow import BusinessType
from app.schemas.case import (
    CaseCreate, CaseUpdate, CaseOut, CaseListItem, CaseStatusAction,
    MaterialCreate, MaterialOut,
    ContractCreate, ContractUpdate, ContractOut,
)

router = APIRouter(prefix="/cases", tags=["案例管理"])


# ── 工具函数 ──────────────────────────────────────────

def _generate_case_no() -> str:
    """生成案例编号：C + YYYYMMDD + 6位随机"""
    now = datetime.now(timezone.utc)
    short_id = uuid.uuid4().hex[:6].upper()
    return f"C{now.strftime('%Y%m%d')}{short_id}"


def _log_status(
    db: Session, case: BizCase, action: str,
    operator_id: int, note: str | None = None,
    from_primary: str | None = None, from_secondary: str | None = None,
    to_primary: str | None = None, to_secondary: str | None = None,
):
    """记录状态流转日志（四维度）"""
    db.add(CaseStatusLog(
        case_id=case.id,
        from_primary=from_primary or (case.primary_status.value if case.primary_status else None),
        from_secondary=from_secondary or (case.secondary_status.value if case.secondary_status else None),
        to_primary=to_primary or case.primary_status.value,
        to_secondary=to_secondary or case.secondary_status.value,
        action=action,
        operator_id=operator_id,
        note=note,
    ))


def _check_case_access(case: BizCase, user: User) -> None:
    """检查用户是否有权访问该案例"""
    roles = user.role_names
    if "manager" in roles:
        return
    if "salesperson" in roles and case.salesperson_id == user.id:
        return
    if "executor" in roles and case.executor_id == user.id:
        return
    raise HTTPException(status_code=403, detail="无权访问此案例")


# ── CRUD ──────────────────────────────────────────────

@router.post("", response_model=CaseOut, status_code=status.HTTP_201_CREATED)
def create_case(
    body: CaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """新建案例（需求登记）"""
    customer = db.query(Customer).filter(Customer.id == body.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")

    case = BizCase(
        case_no=_generate_case_no(),
        title=body.title,
        description=body.description,
        company_id=body.company_id,
        is_new_company=body.is_new_company,
        customer_id=body.customer_id,
        salesperson_id=current_user.id,
        primary_status=CasePrimaryStatus.INTENTION,
        secondary_status=CaseSecondaryStatus.NEGOTIATING,
    )
    db.add(case)
    db.flush()

    # 写入业务类型关联
    for type_id in body.business_type_ids:
        bt = db.query(BusinessType).filter(BusinessType.id == type_id).first()
        if not bt:
            raise HTTPException(status_code=400, detail=f"业务类型 ID={type_id} 不存在")
        db.add(CaseBusinessType(case_id=case.id, business_type_id=type_id))

    # 记录状态日志
    _log_status(db, case, "创建案例", current_user.id,
                from_primary=None, from_secondary=None,
                to_primary=CasePrimaryStatus.INTENTION.value,
                to_secondary=CaseSecondaryStatus.NEGOTIATING.value)

    db.commit()
    db.refresh(case)
    return CaseOut.model_validate(case)


@router.get("", response_model=list[CaseListItem])
def list_cases(
    primary_status: str | None = Query(default=None, description="一级状态过滤"),
    keyword: str | None = Query(default=None, description="搜索关键字"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """案例列表（按角色过滤）"""
    query = db.query(BizCase)

    # 数据权限
    roles = current_user.role_names
    if "manager" not in roles:
        if "executor" in roles and "salesperson" in roles:
            query = query.filter(
                (BizCase.salesperson_id == current_user.id) |
                (BizCase.executor_id == current_user.id)
            )
        elif "executor" in roles:
            query = query.filter(BizCase.executor_id == current_user.id)
        else:
            query = query.filter(BizCase.salesperson_id == current_user.id)

    if primary_status:
        try:
            ps = CasePrimaryStatus(primary_status)
            query = query.filter(BizCase.primary_status == ps)
        except ValueError:
            pass

    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            (BizCase.title.ilike(like)) | (BizCase.case_no.ilike(like))
        )

    cases = query.order_by(BizCase.created_at.desc()).all()
    result = []
    for c in cases:
        item = CaseListItem(
            id=c.id, case_no=c.case_no, title=c.title,
            primary_status=c.primary_status.value,
            secondary_status=c.secondary_status.value,
            customer_id=c.customer_id,
            customer_name=c.customer.name if c.customer else None,
            salesperson_id=c.salesperson_id,
            executor_id=c.executor_id,
            is_escalated=c.is_escalated,
            created_at=c.created_at,
        )
        result.append(item)
    return result


@router.get("/{case_id}", response_model=CaseOut)
def get_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """案例详情"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")
    _check_case_access(case, current_user)
    return CaseOut.model_validate(case)


@router.put("/{case_id}", response_model=CaseOut)
def update_case(
    case_id: int,
    body: CaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """编辑案例（仅意向阶段可编辑基本信息）"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")
    _check_case_access(case, current_user)

    if case.primary_status != CasePrimaryStatus.INTENTION:
        raise HTTPException(status_code=400, detail="仅意向阶段可编辑基本信息")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(case, field, value)

    db.commit()
    db.refresh(case)
    return CaseOut.model_validate(case)


# ── 状态推进 ──────────────────────────────────────────

@router.post("/{case_id}/status", response_model=CaseOut)
def advance_status(
    case_id: int,
    body: CaseStatusAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """状态推进（通用接口）"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")
    _check_case_access(case, current_user)

    old_primary = case.primary_status.value
    old_secondary = case.secondary_status.value

    # 根据 action 执行状态转换
    action = body.action
    current_sec = case.secondary_status

    # 定义允许的状态转换
    transitions = {
        "发送资料": (CaseSecondaryStatus.NEGOTIATING, CaseSecondaryStatus.MATERIAL_PENDING),
        "更新跟进结果": (CaseSecondaryStatus.MATERIAL_PENDING, CaseSecondaryStatus.PENDING_CONTRACT),
        "确认签约付款完成": (CaseSecondaryStatus.PENDING_CONTRACT, CaseSecondaryStatus.PROJECT_STARTED),
        "分配执行流程": (CaseSecondaryStatus.PROJECT_STARTED, CaseSecondaryStatus.FLOW_EXECUTING),
        "流程完成": (CaseSecondaryStatus.FLOW_EXECUTING, CaseSecondaryStatus.PROCESS_DONE),
        "确认移交": (CaseSecondaryStatus.PROCESS_DONE, CaseSecondaryStatus.READY_FOR_HANDOVER),
    }

    if action not in transitions:
        raise HTTPException(status_code=400, detail=f"不支持的操作：{action}")

    expected_from, target_to = transitions[action]
    if current_sec != expected_from:
        raise HTTPException(
            status_code=400,
            detail=f"当前状态为 {current_sec.value}，无法执行 '{action}'",
        )

    # 执行状态转换
    new_primary = get_primary_status(target_to)
    case.primary_status = new_primary
    case.secondary_status = target_to

    # 完成状态设置关闭时间
    if new_primary == CasePrimaryStatus.COMPLETED:
        case.closed_at = datetime.now(timezone.utc)

    # 记录四维度状态日志
    _log_status(db, case, action, current_user.id, body.note,
                from_primary=old_primary, from_secondary=old_secondary,
                to_primary=new_primary.value, to_secondary=target_to.value)

    db.commit()
    db.refresh(case)
    return CaseOut.model_validate(case)


# ── 资料管理 ──────────────────────────────────────────

@router.post("/{case_id}/materials", response_model=MaterialOut, status_code=201)
def add_material(
    case_id: int,
    body: MaterialCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """记录资料发送/接收"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")
    _check_case_access(case, current_user)

    material = CaseMaterial(
        case_id=case_id,
        material_name=body.material_name,
        material_type=body.material_type,
        description=body.description,
        note=body.note,
        operator_id=current_user.id,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return MaterialOut.model_validate(material)


@router.get("/{case_id}/materials", response_model=list[MaterialOut])
def list_materials(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查看资料记录"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")
    _check_case_access(case, current_user)
    return [MaterialOut.model_validate(m) for m in case.materials]


# ── 签约付款 ──────────────────────────────────────────

@router.post("/{case_id}/contract", response_model=ContractOut, status_code=201)
def create_or_update_contract(
    case_id: int,
    body: ContractCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """录入/更新签约付款信息"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")
    _check_case_access(case, current_user)

    if case.contract:
        for field, value in body.model_dump(exclude_unset=True).items():
            setattr(case.contract, field, value)
    else:
        contract = Contract(case_id=case_id, **body.model_dump())
        db.add(contract)

    db.commit()
    db.refresh(case)
    return ContractOut.model_validate(case.contract)


@router.get("/{case_id}/contract", response_model=ContractOut)
def get_contract(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取签约付款信息"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")
    _check_case_access(case, current_user)
    if not case.contract:
        raise HTTPException(status_code=404, detail="尚未录入签约信息")
    return ContractOut.model_validate(case.contract)
