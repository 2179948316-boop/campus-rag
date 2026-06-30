"""知识库管理路由"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List

from app.database import get_db
from app.models import User, KnowledgeBase
from app.schemas import KBCreate, KBResponse
from app.routers.auth import get_current_user
from app.services import vector_service

router = APIRouter(prefix="/api/knowledge-bases", tags=["知识库"])


@router.get("", response_model=List[KBResponse])
async def list_knowledge_bases(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取当前用户的知识库列表"""
    result = await db.execute(
        select(KnowledgeBase)
        .where(KnowledgeBase.user_id == user.id)
        .order_by(KnowledgeBase.created_at.desc())
    )
    return list(result.scalars().all())


@router.post("", response_model=KBResponse)
async def create_knowledge_base(
    data: KBCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """创建知识库"""
    kb = KnowledgeBase(
        user_id=user.id,
        name=data.name,
        description=data.description,
    )
    db.add(kb)
    await db.flush()
    await db.refresh(kb)
    return kb


@router.delete("/{kb_id}")
async def delete_knowledge_base(
    kb_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """删除知识库及其所有向量数据"""
    result = await db.execute(
        select(KnowledgeBase).where(KnowledgeBase.id == kb_id, KnowledgeBase.user_id == user.id)
    )
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在或无权限")

    # 删除 Chroma collection
    vector_service.delete_collection(kb_id)

    await db.delete(kb)
    await db.commit()
    return {"message": "知识库已删除"}
