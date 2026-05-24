"""用户管理 API"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import RoleChecker, get_current_user
from app.core.security import hash_password
from app.models.user import User, UserRole, RoleEnum
from app.schemas.user import UserOut, UserCreate, UserUpdate, RoleAssign

router = APIRouter(prefix="/users", tags=["用户管理"])


def _user_to_out(u: User) -> UserOut:
    return UserOut(
        id=u.id, username=u.username, display_name=u.display_name,
        phone=u.phone, email=u.email, is_active=u.is_active,
        roles=u.role_names, created_at=u.created_at,
    )


# ── CRUD ──────────────────────────────────────────────

@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(RoleChecker(["manager"]))])
def create_user(body: UserCreate, db: Session = Depends(get_db)):
    """创建用户（仅管理者）"""
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=409, detail="用户名已存在")

    # 校验角色
    valid_roles = {r.value for r in RoleEnum}
    for r in body.roles:
        if r not in valid_roles:
            raise HTTPException(status_code=400, detail=f"无效角色：{r}，可选：{valid_roles}")
        # 客户角色不能通过此接口创建（由创建客户自动生成）
        if r == "customer":
            raise HTTPException(status_code=400, detail="客户账号由创建客户时自动生成，不支持手动创建")

    user = User(
        username=body.username,
        password_hash=hash_password(body.password),
        display_name=body.display_name,
        phone=body.phone,
        email=body.email,
    )
    db.add(user)
    db.flush()

    for role_name in body.roles:
        db.add(UserRole(user_id=user.id, role=RoleEnum(role_name)))

    db.commit()
    db.refresh(user)
    return _user_to_out(user)


@router.get("", response_model=list[UserOut],
            dependencies=[Depends(RoleChecker(["manager"]))])
def list_users(db: Session = Depends(get_db)):
    """用户列表（仅管理者）"""
    users = db.query(User).all()
    return [_user_to_out(u) for u in users]


@router.get("/salespersons", response_model=list[UserOut])
def list_salespersons(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """获取所有业务员（用于下拉选择）"""
    users = db.query(User).filter(User.is_active == True).all()
    return [_user_to_out(u) for u in users
            if "salesperson" in u.role_names or "manager" in u.role_names]


@router.get("/executors", response_model=list[UserOut])
def list_executors(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """获取所有执行人（用于分配流程时选择）"""
    users = db.query(User).filter(User.is_active == True).all()
    return [_user_to_out(u) for u in users
            if "executor" in u.role_names or "manager" in u.role_names]


@router.get("/{user_id}", response_model=UserOut,
            dependencies=[Depends(RoleChecker(["manager"]))])
def get_user(user_id: int, db: Session = Depends(get_db)):
    """用户详情（仅管理者）"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return _user_to_out(user)


@router.put("/{user_id}", response_model=UserOut,
            dependencies=[Depends(RoleChecker(["manager"]))])
def update_user(user_id: int, body: UserUpdate, db: Session = Depends(get_db)):
    """更新用户信息（仅管理者）"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return _user_to_out(user)


@router.put("/{user_id}/roles", response_model=UserOut,
            dependencies=[Depends(RoleChecker(["manager"]))])
def assign_roles(user_id: int, body: RoleAssign, db: Session = Depends(get_db)):
    """分配角色（仅管理者）"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    valid_roles = {r.value for r in RoleEnum}
    for r in body.roles:
        if r not in valid_roles:
            raise HTTPException(status_code=400, detail=f"无效角色：{r}")

    # 清空原有角色并重新分配
    db.query(UserRole).filter(UserRole.user_id == user_id).delete()
    for role_name in body.roles:
        db.add(UserRole(user_id=user_id, role=RoleEnum(role_name)))
    db.commit()
    db.refresh(user)
    return _user_to_out(user)
