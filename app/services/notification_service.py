"""通知服务 — 在关键业务节点自动生成通知记录"""

from sqlalchemy.orm import Session

from app.models.notification import Notification, NotificationType


def notify_status_change(db: Session, case_id: int, user_ids: list[int], title: str, content: str | None = None):
    """状态变更通知"""
    for uid in user_ids:
        db.add(Notification(
            user_id=uid, case_id=case_id,
            type=NotificationType.STATUS_CHANGE,
            title=title, content=content,
        ))


def notify_task_assign(db: Session, case_id: int, executor_id: int, case_title: str):
    """新任务分配通知"""
    db.add(Notification(
        user_id=executor_id, case_id=case_id,
        type=NotificationType.TASK_ASSIGN,
        title=f"新任务分配：{case_title}",
        content="您已被分配为该案例的执行人，请及时处理。",
    ))


def notify_escalation(db: Session, case_id: int, manager_ids: list[int], case_title: str, reason: str):
    """升级处理通知（通知所有管理者）"""
    for uid in manager_ids:
        db.add(Notification(
            user_id=uid, case_id=case_id,
            type=NotificationType.ESCALATION,
            title=f"升级处理：{case_title}",
            content=f"升级原因：{reason}",
        ))


def notify_confirm_request(db: Session, case_id: int, customer_user_id: int, case_title: str, step_name: str):
    """客户确认请求通知"""
    db.add(Notification(
        user_id=customer_user_id, case_id=case_id,
        type=NotificationType.CONFIRM_REQUEST,
        title=f"请确认：{case_title} - {step_name}",
        content=f"步骤「{step_name}」已完成，请您确认。",
    ))
