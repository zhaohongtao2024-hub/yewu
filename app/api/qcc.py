"""企查查公司信息查询 API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.models.user import User
from app.services import qcc_scraper

router = APIRouter(prefix="/qcc", tags=["企查查"])


def _get_qcc_cfg():
    s = get_settings()
    if not s.QCC_USERNAME or not s.QCC_PASSWORD:
        raise HTTPException(status_code=503, detail="企查查账号未配置，请检查 .env 文件")
    return s.QCC_USERNAME, s.QCC_PASSWORD, s.QCC_SESSION_FILE


# ── 响应模型 ──────────────────────────────────────────

class CompanyCandidate(BaseModel):
    name: str
    area: str = ""
    url: str = ""


class ShareholderInfo(BaseModel):
    name: str
    ratio: float | None = None
    is_legal_person: bool = False


class CompanyDetailOut(BaseModel):
    company_name: str
    unified_credit_code: str | None = None
    registered_address: str | None = None
    registered_capital: str | None = None
    legal_person_name: str | None = None
    business_scope: str | None = None
    shareholders: list[ShareholderInfo] = []


# ── 接口 ──────────────────────────────────────────────

@router.get("/search", response_model=list[CompanyCandidate])
async def search_company(
    name: str = Query(..., min_length=1, description="公司名称关键词"),
    current_user: User = Depends(get_current_user),
):
    """
    通过企查查搜索公司名称，返回候选列表（最多10条）。
    前端可将结果展示为下拉选择框。
    """
    username, password, session_file = _get_qcc_cfg()
    try:
        results = await qcc_scraper.search_company(name, username, password, session_file)
        return [CompanyCandidate(**r) for r in results]
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败：{e}")


@router.get("/detail", response_model=CompanyDetailOut)
async def get_company_detail(
    company_name: str = Query(..., min_length=1, description="公司全称"),
    detail_url: str = Query(default=None, description="企查查详情页 URL（可选，有则直接访问）"),
    current_user: User = Depends(get_current_user),
):
    """
    抓取指定公司的工商详情（信用代码、地址、法人、注册资本、股东等）。
    提交客户/公司表单时调用，回填字段并将股东数据纳入保存范围。
    """
    username, password, session_file = _get_qcc_cfg()
    try:
        detail = await qcc_scraper.get_company_detail(
            company_name, username, password, session_file, detail_url
        )
        return CompanyDetailOut(**detail)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"抓取失败：{e}")
