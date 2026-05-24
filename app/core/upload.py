"""文件上传工具 — 封装文件保存逻辑"""

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import UploadFile, HTTPException

from app.core.config import get_settings


def _ensure_dir(dir_path: str) -> None:
    """确保目录存在"""
    os.makedirs(dir_path, exist_ok=True)


def _safe_filename(original: str) -> str:
    """生成安全的唯一文件名，保留原始扩展名"""
    ext = Path(original).suffix.lower() if original else ""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    short_id = uuid.uuid4().hex[:6]
    return f"{timestamp}_{short_id}{ext}"


async def save_upload_file(
    file: UploadFile,
    category: str,
    entity_id: int,
    max_size_mb: int = 20,
) -> str:
    """保存上传文件，返回相对路径

    Args:
        file: FastAPI UploadFile 对象
        category: 存储分类 (materials / licenses / shareholders / id_cards)
        entity_id: 关联实体 ID (case_id / company_id / shareholder_id)
        max_size_mb: 最大文件大小 (MB)

    Returns:
        相对路径，如 materials/case_1/20260523_a1b2c3.pdf
    """
    settings = get_settings()

    # 验证文件
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")

    # 读取文件内容
    content = await file.read()
    if len(content) > max_size_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"文件大小超过 {max_size_mb}MB 限制")

    # 构建存储路径
    relative_dir = f"{category}/{category.rstrip('s')}_{entity_id}"
    absolute_dir = os.path.join(settings.UPLOAD_DIR, relative_dir)
    _ensure_dir(absolute_dir)

    safe_name = _safe_filename(file.filename)
    relative_path = f"{relative_dir}/{safe_name}"
    absolute_path = os.path.join(settings.UPLOAD_DIR, relative_path)

    # 写入文件
    with open(absolute_path, "wb") as f:
        f.write(content)

    return relative_path


def delete_file(relative_path: str) -> bool:
    """删除上传的文件"""
    settings = get_settings()
    absolute_path = os.path.join(settings.UPLOAD_DIR, relative_path)
    if os.path.exists(absolute_path):
        os.remove(absolute_path)
        return True
    return False
