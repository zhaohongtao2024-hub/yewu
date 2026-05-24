"""应用配置"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # 项目信息
    PROJECT_NAME: str = "流程协同系统"
    VERSION: str = "0.1.0"
    API_PREFIX: str = "/api"

    # 数据库
    DATABASE_URL: str = "sqlite:///./flow_collab.db"

    # JWT
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 小时

    # 文件上传
    UPLOAD_DIR: str = "uploads"

    # 企查查账号
    QCC_USERNAME: str = ""
    QCC_PASSWORD: str = ""
    QCC_SESSION_FILE: str = ".qcc_session.json"  # 登录 session 缓存文件

    # CORS
    CORS_ORIGINS: list[str] = ["*"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
