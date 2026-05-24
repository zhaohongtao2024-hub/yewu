"""知识库 API（M6）"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, RoleChecker
from app.models.user import User
from app.models.knowledge import KnowledgeArticle
from app.schemas.knowledge import (
    KnowledgeCreate, KnowledgeUpdate, KnowledgeOut, KnowledgeBrief,
)

router = APIRouter(prefix="/knowledge", tags=["知识库"])


def _article_to_out(a: KnowledgeArticle) -> KnowledgeOut:
    return KnowledgeOut(
        id=a.id, title=a.title, content=a.content,
        category=a.category,
        business_type_code=a.business_type_code,
        flow_step_name=a.flow_step_name,
        is_active=a.is_active,
        created_by=a.created_by,
        author_name=a.author.real_name if a.author else None,
        created_at=a.created_at,
        updated_at=a.updated_at,
    )


# ── CRUD ──────────────────────────────────────────────

@router.get("", response_model=list[KnowledgeBrief])
def list_articles(
    category: str | None = Query(default=None),
    business_type_code: str | None = Query(default=None),
    flow_step_name: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """知识库列表（支持按分类、业务类型、流程步骤过滤）"""
    query = db.query(KnowledgeArticle).filter(KnowledgeArticle.is_active == True)
    if category:
        query = query.filter(KnowledgeArticle.category == category)
    if business_type_code:
        query = query.filter(KnowledgeArticle.business_type_code == business_type_code)
    if flow_step_name:
        query = query.filter(KnowledgeArticle.flow_step_name == flow_step_name)

    articles = query.order_by(KnowledgeArticle.created_at.desc()).all()
    return [KnowledgeBrief.model_validate(a) for a in articles]


@router.get("/search", response_model=list[KnowledgeBrief])
def search_articles(
    q: str = Query(..., min_length=1, description="搜索关键字"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """搜索知识库"""
    like = f"%{q}%"
    articles = (
        db.query(KnowledgeArticle)
        .filter(
            KnowledgeArticle.is_active == True,
            (KnowledgeArticle.title.ilike(like)) |
            (KnowledgeArticle.content.ilike(like)),
        )
        .order_by(KnowledgeArticle.created_at.desc())
        .all()
    )
    return [KnowledgeBrief.model_validate(a) for a in articles]


@router.get("/{article_id}", response_model=KnowledgeOut)
def get_article(
    article_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """知识条目详情"""
    article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    return _article_to_out(article)


@router.post("", response_model=KnowledgeOut, status_code=201,
             dependencies=[Depends(RoleChecker(["manager"]))])
def create_article(
    body: KnowledgeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """新增知识条目（仅管理者）"""
    article = KnowledgeArticle(
        title=body.title,
        content=body.content,
        category=body.category,
        business_type_code=body.business_type_code,
        flow_step_name=body.flow_step_name,
        created_by=current_user.id,
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    return _article_to_out(article)


@router.put("/{article_id}", response_model=KnowledgeOut,
            dependencies=[Depends(RoleChecker(["manager"]))])
def update_article(
    article_id: int,
    body: KnowledgeUpdate,
    db: Session = Depends(get_db),
):
    """编辑知识条目（仅管理者）"""
    article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(article, field, value)
    db.commit()
    db.refresh(article)
    return _article_to_out(article)


@router.delete("/{article_id}", status_code=204,
               dependencies=[Depends(RoleChecker(["manager"]))])
def delete_article(article_id: int, db: Session = Depends(get_db)):
    """软删除知识条目"""
    article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    article.is_active = False
    db.commit()


# ── AI 问答预留接口 ───────────────────────────────────

@router.post("/ai/ask")
def ai_ask(
    question: str = Query(..., description="问题"),
    _: User = Depends(get_current_user),
):
    """AI 辅助问答（预留接口，后期接入）"""
    return {
        "status": "not_implemented",
        "message": "AI 问答功能尚未接入，请使用知识库搜索",
        "question": question,
    }
