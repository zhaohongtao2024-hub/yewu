"""FastAPI 应用入口"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.database import engine, Base

settings = get_settings()

# 导入所有模型以确保表被创建（注意顺序：被引用的模型必须先导入）
import app.models.user  # noqa
import app.models.customer  # noqa
import app.models.status_log  # noqa  ← BizCase 引用 CaseStatusLog，须先导入
import app.models.case  # noqa
import app.models.flow  # noqa
import app.models.escalation  # noqa
import app.models.notification  # noqa
import app.models.knowledge  # noqa

# 创建所有表
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_PREFIX}/openapi.json",
    docs_url=f"{settings.API_PREFIX}/docs",
    redoc_url=f"{settings.API_PREFIX}/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 注册路由 ──────────────────────────────────────────

from app.api import auth, users, customers, cases, flow_config, flow_engine, escalations, notifications, client_portal, knowledge, uploads, qcc
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(users.router, prefix=settings.API_PREFIX)
app.include_router(customers.router, prefix=settings.API_PREFIX)
app.include_router(cases.router, prefix=settings.API_PREFIX)
app.include_router(flow_config.router, prefix=settings.API_PREFIX)
app.include_router(flow_engine.router, prefix=settings.API_PREFIX)
app.include_router(escalations.router, prefix=settings.API_PREFIX)
app.include_router(notifications.router, prefix=settings.API_PREFIX)
app.include_router(client_portal.router, prefix=settings.API_PREFIX)
app.include_router(knowledge.router, prefix=settings.API_PREFIX)
app.include_router(uploads.router, prefix=settings.API_PREFIX)
app.include_router(qcc.router, prefix=settings.API_PREFIX)

# ── 静态文件服务（上传文件可通过 HTTP 访问）────────────
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


@app.on_event("shutdown")
async def on_shutdown():
    """应用关闭时释放 Playwright 浏览器资源"""
    from app.services import qcc_scraper
    await qcc_scraper.shutdown()


@app.get("/")
def root():
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": f"{settings.API_PREFIX}/docs",
    }
