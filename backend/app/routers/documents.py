"""文档管理路由"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List

from app.database import get_db
from app.models import User
from app.schemas import DocumentResponse
from app.routers.auth import get_current_user
from app.services.document_service import process_document_upload, delete_document, get_documents_by_kb
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/documents", tags=["文档管理"])


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    kb_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    上传文档到知识库。
    自动执行：解析 → 切片 → 向量化 → 存储
    支持格式：PDF, DOCX, HTML, TXT
    """
    allowed_types = {"pdf", "docx", "html", "htm", "txt"}
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in allowed_types:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式: {ext}，支持: {', '.join(allowed_types)}")

    try:
        doc = await process_document_upload(db, file, kb_id, user.id)
        return doc
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文档处理失败: {str(e)}")


@router.get("/{kb_id}", response_model=List[DocumentResponse])
async def list_documents(
    kb_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取知识库下的文档列表"""
    docs = await get_documents_by_kb(db, kb_id, user.id)
    return docs


@router.delete("/{doc_id}")
async def remove_document(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """删除文档（同时删除向量数据和文件）"""
    try:
        await delete_document(db, doc_id, user.id)
        return {"message": "文档已删除"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
