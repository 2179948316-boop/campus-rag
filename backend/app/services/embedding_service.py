"""Embedding 服务 - 通过 Ollama API 生成文本向量"""
import httpx
from typing import List
from app.config import get_settings

settings = get_settings()


async def get_embedding(text: str) -> List[float]:
    """获取单个文本的 embedding 向量"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/embed",
            json={
                "model": settings.EMBEDDING_MODEL,
                "input": text,
            }
        )
        response.raise_for_status()
        data = response.json()
        return data["embeddings"][0]


async def get_embeddings(texts: List[str]) -> List[List[float]]:
    """批量获取文本的 embedding 向量"""
    if not texts:
        return []
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/embed",
            json={
                "model": settings.EMBEDDING_MODEL,
                "input": texts,
            }
        )
        response.raise_for_status()
        data = response.json()
        return data["embeddings"]
