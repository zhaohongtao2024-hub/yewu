"""流程引擎 API — 流程实例运行 & 步骤推进"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.customer import Customer
from app.models.case import (
    BizCase, CasePrimaryStatus, CaseSecondaryStatus, get_primary_status,
)
from app.models.flow import (
    WorkflowTemplate, CaseWorkflow, CaseWorkflowStep,
    CaseWorkflowStatus, WorkflowStepStatus,
)
from app.models.status_log import CaseStatusLog
from app.schemas.flow import (
    WorkflowStartRequest, CaseWorkflowOut, CaseWorkflowStepOut,
    StepSubmitRequest, StepRollbackRequest, CustomerConfirmRequest,
)
from app.services.notification_service import (
    notify_task_assign, notify_confirm_request, notify_status_change,
)

router = APIRouter(tags=["流程执行"])


def _log_status(db, case, action, operator_id, note=None,
                from_p=None, from_s=None, to_p=None, to_s=None):
    """记录四维度状态日志"""
    db.add(CaseStatusLog(
        case_id=case.id,
        from_primary=from_p or case.primary_status.value,
        from_secondary=from_s or case.secondary_status.value,
        to_primary=to_p or case.primary_status.value,
        to_secondary=to_s or case.secondary_status.value,
        action=action, operator_id=operator_id, note=note,
    ))


def _workflow_to_out(wf: CaseWorkflow) -> CaseWorkflowOut:
    return CaseWorkflowOut(
        id=wf.id, case_id=wf.case_id, template_id=wf.template_id,
        total_steps=wf.total_steps, current_step=wf.current_step,
        status=wf.status.value,
        executor_id=wf.executor_id,
        started_at=wf.started_at, completed_at=wf.completed_at,
        steps=[CaseWorkflowStepOut.model_validate(s) for s in wf.steps],
    )


# ── 启动流程 ──────────────────────────────────────────

@router.post("/cases/{case_id}/workflow", response_model=CaseWorkflowOut, status_code=201)
def start_workflow(
    case_id: int,
    body: WorkflowStartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """立项 → 分配执行人 → 创建流程实例"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")

    if case.secondary_status != CaseSecondaryStatus.PROJECT_STARTED:
        raise HTTPException(status_code=400,
                            detail=f"当前状态为 {case.secondary_status.value}，无法启动流程")

    if case.workflow:
        raise HTTPException(status_code=400, detail="该案例已有流程实例")

    # 校验模板
    template = db.query(WorkflowTemplate).filter(WorkflowTemplate.id == body.template_id).first()
    if not template or not template.steps:
        raise HTTPException(status_code=404, detail="流程模板不存在或无步骤")

    # 校验执行人
    executor = db.query(User).filter(User.id == body.executor_id).first()
    if not executor:
        raise HTTPException(status_code=404, detail="执行人不存在")

    old_secondary = case.secondary_status.value

    # 创建流程实例
    total = len(template.steps)
    workflow = CaseWorkflow(
        case_id=case_id,
        template_id=template.id,
        total_steps=total,
        current_step=1,
        status=CaseWorkflowStatus.RUNNING,
        executor_id=body.executor_id,
    )
    db.add(workflow)
    db.flush()

    # 创建所有步骤记录
    for step_def in template.steps:
        step = CaseWorkflowStep(
            case_workflow_id=workflow.id,
            template_step_id=step_def.id,
            step_no=step_def.step_no,
            step_name=step_def.step_name,
            status=WorkflowStepStatus.PENDING,
            executor_id=body.executor_id,
        )
        if step_def.step_no == 1:
            step.status = WorkflowStepStatus.IN_PROGRESS
            step.started_at = datetime.now(timezone.utc)
        db.add(step)

    # 更新案例
    case.executor_id = body.executor_id
    case.secondary_status = CaseSecondaryStatus.FLOW_EXECUTING
    case.primary_status = CasePrimaryStatus.PROCESSING

    _log_status(db, case, "分配执行流程", current_user.id,
                from_s=old_secondary,
                to_s=CaseSecondaryStatus.FLOW_EXECUTING.value)

    # 通知执行人
    notify_task_assign(db, case_id, body.executor_id, case.title)

    db.commit()
    db.refresh(workflow)
    return _workflow_to_out(workflow)


# ── 流程实例详情 ──────────────────────────────────────

@router.get("/cases/{case_id}/workflow", response_model=CaseWorkflowOut)
def get_workflow(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查询案例关联的流程实例"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")
    if not case.workflow:
        raise HTTPException(status_code=404, detail="该案例暂无流程实例")
    return _workflow_to_out(case.workflow)


# ── 提交当前步骤 ──────────────────────────────────────

@router.post("/cases/{case_id}/workflow/submit-step", response_model=CaseWorkflowOut)
def submit_step(
    case_id: int,
    body: StepSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """提交当前步骤 → 自动推进到下一步或完成"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case or not case.workflow:
        raise HTTPException(status_code=404, detail="案例或流程不存在")

    wf = case.workflow
    if wf.status not in (CaseWorkflowStatus.RUNNING, CaseWorkflowStatus.PENDING_CONFIRM):
        raise HTTPException(status_code=400, detail=f"流程状态为 {wf.status.value}，无法提交步骤")

    # 找到当前步骤
    current_step = None
    for s in wf.steps:
        if s.step_no == wf.current_step:
            current_step = s
            break
    if not current_step:
        raise HTTPException(status_code=500, detail="当前步骤记录丢失")

    old_secondary = case.secondary_status.value

    # 完成当前步骤
    current_step.status = WorkflowStepStatus.COMPLETED
    current_step.result = body.result
    current_step.submitted_at = datetime.now(timezone.utc)

    # 检查是否需要客户确认
    template_step = current_step.template_step
    if template_step and template_step.need_customer_confirm:
        current_step.status = WorkflowStepStatus.PENDING_CONFIRM
        wf.status = CaseWorkflowStatus.PENDING_CONFIRM
        case.secondary_status = CaseSecondaryStatus.PENDING_CONFIRM
        _log_status(db, case, f"步骤{wf.current_step}完成，待客户确认",
                    current_user.id, from_s=old_secondary,
                    to_s=CaseSecondaryStatus.PENDING_CONFIRM.value)
        # 通知客户确认
        customer = db.query(Customer).filter(Customer.id == case.customer_id).first()
        if customer and customer.user_id:
            notify_confirm_request(db, case_id, customer.user_id, case.title, current_step.step_name)
        db.commit()
        db.refresh(wf)
        return _workflow_to_out(wf)

    # 推进到下一步或完成
    _advance_workflow(db, case, wf, current_user.id, old_secondary, body.result)
    db.commit()
    db.refresh(wf)
    return _workflow_to_out(wf)


# ── 客户确认 ──────────────────────────────────────────

@router.post("/cases/{case_id}/workflow/customer-confirm", response_model=CaseWorkflowOut)
def customer_confirm(
    case_id: int,
    body: CustomerConfirmRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """客户确认/退回"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case or not case.workflow:
        raise HTTPException(status_code=404, detail="案例或流程不存在")

    wf = case.workflow
    if wf.status != CaseWorkflowStatus.PENDING_CONFIRM:
        raise HTTPException(status_code=400, detail="当前流程不在待客户确认状态")

    current_step = None
    for s in wf.steps:
        if s.step_no == wf.current_step:
            current_step = s
            break

    old_secondary = case.secondary_status.value

    current_step.customer_confirmed = body.confirmed
    current_step.customer_feedback = body.feedback
    current_step.confirmed_at = datetime.now(timezone.utc)

    if body.confirmed:
        # 确认通过 → 完成步骤并推进
        current_step.status = WorkflowStepStatus.COMPLETED
        _advance_workflow(db, case, wf, current_user.id, old_secondary, "客户确认通过")
    else:
        # 退回 → 步骤回到进行中
        current_step.status = WorkflowStepStatus.IN_PROGRESS
        current_step.customer_confirmed = False
        wf.status = CaseWorkflowStatus.RUNNING
        case.secondary_status = CaseSecondaryStatus.FLOW_EXECUTING
        _log_status(db, case, "客户退回补充", current_user.id,
                    body.feedback, from_s=old_secondary,
                    to_s=CaseSecondaryStatus.FLOW_EXECUTING.value)

    db.commit()
    db.refresh(wf)
    return _workflow_to_out(wf)


# ── 步骤退回 ──────────────────────────────────────────

@router.post("/cases/{case_id}/workflow/rollback-step", response_model=CaseWorkflowOut)
def rollback_step(
    case_id: int,
    body: StepRollbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """退回当前步骤到上一步"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case or not case.workflow:
        raise HTTPException(status_code=404, detail="案例或流程不存在")

    wf = case.workflow
    if wf.current_step <= 1:
        raise HTTPException(status_code=400, detail="已是第一步，无法退回")

    old_secondary = case.secondary_status.value

    # 标记当前步骤退回
    for s in wf.steps:
        if s.step_no == wf.current_step:
            s.status = WorkflowStepStatus.ROLLED_BACK
            s.result = f"退回原因: {body.reason}"
            break

    # 回到上一步
    wf.current_step -= 1
    wf.status = CaseWorkflowStatus.RUNNING

    for s in wf.steps:
        if s.step_no == wf.current_step:
            s.status = WorkflowStepStatus.IN_PROGRESS
            s.started_at = datetime.now(timezone.utc)
            s.submitted_at = None
            break

    case.secondary_status = CaseSecondaryStatus.FLOW_EXECUTING
    _log_status(db, case, f"退回步骤{wf.current_step + 1}", current_user.id,
                body.reason, from_s=old_secondary,
                to_s=CaseSecondaryStatus.FLOW_EXECUTING.value)

    db.commit()
    db.refresh(wf)
    return _workflow_to_out(wf)


# ── 状态日志查询 ──────────────────────────────────────

@router.get("/cases/{case_id}/status-logs", response_model=list[dict])
def get_status_logs(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查看案例的状态流转日志"""
    logs = (
        db.query(CaseStatusLog)
        .filter(CaseStatusLog.case_id == case_id)
        .order_by(CaseStatusLog.created_at.asc())
        .all()
    )
    return [
        {
            "id": log.id, "case_id": log.case_id,
            "from_primary": log.from_primary, "from_secondary": log.from_secondary,
            "to_primary": log.to_primary, "to_secondary": log.to_secondary,
            "action": log.action, "operator_id": log.operator_id,
            "note": log.note, "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


# ── 内部辅助 ──────────────────────────────────────────

def _advance_workflow(db, case, wf, operator_id, old_secondary, note=None):
    """推进到下一步或完成流程"""
    if wf.current_step < wf.total_steps:
        wf.current_step += 1
        wf.status = CaseWorkflowStatus.RUNNING
        for s in wf.steps:
            if s.step_no == wf.current_step:
                s.status = WorkflowStepStatus.IN_PROGRESS
                s.started_at = datetime.now(timezone.utc)
                break
        case.secondary_status = CaseSecondaryStatus.FLOW_EXECUTING
        _log_status(db, case, f"推进到步骤{wf.current_step}", operator_id,
                    note, from_s=old_secondary,
                    to_s=CaseSecondaryStatus.FLOW_EXECUTING.value)
    else:
        wf.status = CaseWorkflowStatus.COMPLETED
        wf.completed_at = datetime.now(timezone.utc)
        case.primary_status = CasePrimaryStatus.COMPLETED
        case.secondary_status = CaseSecondaryStatus.PROCESS_DONE
        _log_status(db, case, "所有步骤完成", operator_id,
                    note, from_s=old_secondary,
                    to_p=CasePrimaryStatus.COMPLETED.value,
                    to_s=CaseSecondaryStatus.PROCESS_DONE.value)
