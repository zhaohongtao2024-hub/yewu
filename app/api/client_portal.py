"""客户门户 API — 客户登录后可查看自己的案例进度、确认步骤"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.customer import Customer
from app.models.case import BizCase
from app.models.flow import CaseWorkflow
from app.schemas.case import CaseOut
from app.schemas.flow import CaseWorkflowOut, CaseWorkflowStepOut

router = APIRouter(prefix="/portal", tags=["客户门户"])


def _get_customer(db: Session, user: User) -> Customer:
    """根据当前登录用户获取关联的客户记录"""
    customer = db.query(Customer).filter(Customer.user_id == user.id).first()
    if not customer:
        raise HTTPException(status_code=403, detail="您不是客户用户，无法访问客户门户")
    return customer


@router.get("/my-cases", response_model=list[CaseOut])
def my_cases(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """客户查看自己的案例列表"""
    customer = _get_customer(db, current_user)
    cases = (
        db.query(BizCase)
        .filter(BizCase.customer_id == customer.id)
        .order_by(BizCase.created_at.desc())
        .all()
    )
    return [CaseOut.model_validate(c) for c in cases]


@router.get("/my-cases/{case_id}", response_model=CaseOut)
def my_case_detail(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """客户查看案例详情"""
    customer = _get_customer(db, current_user)
    case = db.query(BizCase).filter(
        BizCase.id == case_id, BizCase.customer_id == customer.id
    ).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在或无权查看")
    return CaseOut.model_validate(case)


@router.get("/my-cases/{case_id}/workflow", response_model=CaseWorkflowOut | None)
def my_case_workflow(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """客户查看案例的流程进度"""
    customer = _get_customer(db, current_user)
    case = db.query(BizCase).filter(
        BizCase.id == case_id, BizCase.customer_id == customer.id
    ).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在或无权查看")
    if not case.workflow:
        return None
    wf = case.workflow
    return CaseWorkflowOut(
        id=wf.id, case_id=wf.case_id, template_id=wf.template_id,
        total_steps=wf.total_steps, current_step=wf.current_step,
        status=wf.status.value,
        executor_id=wf.executor_id,
        started_at=wf.started_at, completed_at=wf.completed_at,
        steps=[CaseWorkflowStepOut.model_validate(s) for s in wf.steps],
    )
