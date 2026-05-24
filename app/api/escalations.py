"""升级处理 API"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, RoleChecker
from app.models.user import User
from app.models.case import BizCase, CasePrimaryStatus, CaseSecondaryStatus
from app.models.flow import CaseWorkflow, CaseWorkflowStatus
from app.models.escalation import Escalation, EscalationStatus
from app.models.status_log import CaseStatusLog
from app.models.user import UserRole, RoleEnum
from app.services.notification_service import notify_escalation

router = APIRouter(prefix="/escalations", tags=["升级处理"])


# ── Schema ────────────────────────────────────────────

class EscalationCreate(BaseModel):
    case_id: int
    trigger_reason: str = Field(..., min_length=1)


class EscalationResolve(BaseModel):
    handler_opinion: str = Field(..., min_length=1)
    resolution: str = Field(..., min_length=1)
    new_executor_id: int | None = None
    restore_flow: bool = False  # 是否恢复流程


class EscalationOut(BaseModel):
    id: int
    case_id: int
    triggered_by: int
    trigger_reason: str
    interrupted_status: str
    interrupted_step: int | None = None
    status: str
    handler_id: int | None = None
    handler_opinion: str | None = None
    resolution: str | None = None
    new_executor_id: int | None = None
    created_at: datetime
    resolved_at: datetime | None = None
    model_config = {"from_attributes": True}


def _log_status(db, case, action, operator_id, note=None,
                from_s=None, to_s=None, from_p=None, to_p=None):
    db.add(CaseStatusLog(
        case_id=case.id,
        from_primary=from_p or case.primary_status.value,
        from_secondary=from_s or case.secondary_status.value,
        to_primary=to_p or case.primary_status.value,
        to_secondary=to_s or case.secondary_status.value,
        action=action, operator_id=operator_id, note=note,
    ))


# ── 发起升级 ──────────────────────────────────────────

@router.post("", response_model=EscalationOut, status_code=201)
def create_escalation(
    body: EscalationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """发起升级处理"""
    case = db.query(BizCase).filter(BizCase.id == body.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")

    if case.is_escalated:
        raise HTTPException(status_code=400, detail="该案例已在升级处理中")

    old_secondary = case.secondary_status.value
    interrupted_step = None
    if case.workflow:
        interrupted_step = case.workflow.current_step
        case.workflow.status = CaseWorkflowStatus.ESCALATED

    esc = Escalation(
        case_id=case.id,
        triggered_by=current_user.id,
        trigger_reason=body.trigger_reason,
        interrupted_status=old_secondary,
        interrupted_step=interrupted_step,
        status=EscalationStatus.PENDING,
    )
    db.add(esc)

    # 更新案例状态
    case.is_escalated = True
    case.primary_status = CasePrimaryStatus.ESCALATED
    case.secondary_status = CaseSecondaryStatus.ESCALATION

    _log_status(db, case, "发起升级处理", current_user.id,
                body.trigger_reason, from_s=old_secondary,
                to_p=CasePrimaryStatus.ESCALATED.value,
                to_s=CaseSecondaryStatus.ESCALATION.value)

    # 通知所有管理者
    manager_ids = [r.user_id for r in db.query(UserRole).filter(UserRole.role == RoleEnum.MANAGER).all()]
    notify_escalation(db, case.id, manager_ids, case.title, body.trigger_reason)

    db.commit()
    db.refresh(esc)
    return EscalationOut.model_validate(esc)


# ── 升级处理列表 ──────────────────────────────────────

@router.get("", response_model=list[EscalationOut])
def list_escalations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """升级处理列表"""
    query = db.query(Escalation)
    if "manager" not in current_user.role_names:
        query = query.filter(Escalation.triggered_by == current_user.id)
    return [EscalationOut.model_validate(e) for e in
            query.order_by(Escalation.created_at.desc()).all()]


# ── 处理升级 ──────────────────────────────────────────

@router.post("/{esc_id}/resolve", response_model=EscalationOut,
             dependencies=[Depends(RoleChecker(["manager"]))])
def resolve_escalation(
    esc_id: int,
    body: EscalationResolve,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """管理者处理升级"""
    esc = db.query(Escalation).filter(Escalation.id == esc_id).first()
    if not esc:
        raise HTTPException(status_code=404, detail="升级记录不存在")

    if esc.status not in (EscalationStatus.PENDING, EscalationStatus.PROCESSING):
        raise HTTPException(status_code=400, detail="该升级已处理完毕")

    case = db.query(BizCase).filter(BizCase.id == esc.case_id).first()

    esc.handler_id = current_user.id
    esc.handler_opinion = body.handler_opinion
    esc.resolution = body.resolution
    esc.new_executor_id = body.new_executor_id
    esc.resolved_at = datetime.now(timezone.utc)

    if body.restore_flow and case.workflow:
        # 恢复流程
        esc.status = EscalationStatus.RESTORED
        case.is_escalated = False

        # 重新指派执行人
        if body.new_executor_id:
            case.executor_id = body.new_executor_id
            case.workflow.executor_id = body.new_executor_id

        case.workflow.status = CaseWorkflowStatus.RUNNING
        case.primary_status = CasePrimaryStatus.PROCESSING
        case.secondary_status = CaseSecondaryStatus.FLOW_EXECUTING

        _log_status(db, case, "升级处理完成，恢复流程", current_user.id,
                    body.resolution,
                    from_p=CasePrimaryStatus.ESCALATED.value,
                    from_s=CaseSecondaryStatus.ESCALATION.value,
                    to_p=CasePrimaryStatus.PROCESSING.value,
                    to_s=CaseSecondaryStatus.FLOW_EXECUTING.value)
    else:
        esc.status = EscalationStatus.RESOLVED
        case.is_escalated = False

        # 恢复到中断前的状态
        case.secondary_status = CaseSecondaryStatus(esc.interrupted_status)
        from app.models.case import get_primary_status
        case.primary_status = get_primary_status(case.secondary_status)

        _log_status(db, case, "升级处理完成", current_user.id,
                    body.resolution,
                    from_p=CasePrimaryStatus.ESCALATED.value,
                    from_s=CaseSecondaryStatus.ESCALATION.value,
                    to_s=esc.interrupted_status)

    db.commit()
    db.refresh(esc)
    return EscalationOut.model_validate(esc)
