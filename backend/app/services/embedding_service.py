"""Embedding 服务 - 支持 Ollama（本地）和 OpenAI 兼容 API（云端）双模式

通过 .env 中 EMBEDDING_PROVIDER 切换：
  - "ollama"：调用本地 Ollama（默认，768 维）
  - "openai"：调用 OpenAI 兼容 API

⚠️ 切换 Embedding 模型后，必须重建知识库向量（维度不同，旧向量不兼容）
"""
import httpx
import logging
from typing import List
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


def _is_openai_mode() -> bool:
    return settings.EMBEDDING_PROVIDER == "openai"


def _get_headers() -> dict:
    if _is_openai_mode():
        return {
            "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }
    return {}


def _get_embedding_model() -> str:
    if _is_openai_mode() and settings.OPENAI_EMBEDDING_MODEL:
        return settings.OPENAI_EMBEDDING_MODEL
    return settings.EMBEDDING_MODEL


async def get_embedding(text: str) -> List[float]:
    """获取单个文本的 embedding 向量"""
    if _is_openai_mode():
        results = await _openai_embeddings([text])
        return results[0]
    else:
        return await _ollama_get_embedding(text)


async def get_embeddings(texts: List[str]) -> List[List[float]]:
    """批量获取文本的 embedding 向量"""
    if not texts:
        return []
    if _is_openai_mode():
        return await _openai_embeddings(texts)
    else:
        return await _ollama_get_embeddings(texts)


# ==================== Ollama 模式 ====================

async def _ollama_get_embedding(text: str) -> List[float]:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/embed",
            json={
                "model": settings.EMBEDDING_MODEL,
                "input": text,
            }
        )
        response.raise_for_status()
        return response.json()["embeddings"][0]


async def _ollama_get_embeddings(texts: List[str]) -> List[List[float]]:
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/embed",
            json={
                "model": settings.EMBEDDING_MODEL,
                "input": texts,
            }
        )
        response.raise_for_status()
        return response.json()["embeddings"]


# ==================== OpenAI 兼容模式 ====================

async def _openai_embeddings(texts: List[str]) -> List[List[float]]:
    """OpenAI 兼容 API 批量 embedding"""
    model = _get_embedding_model()
    url = f"{settings.OPENAI_BASE_URL}/embeddings"
    headers = _get_headers()

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            url,
            json={"model": model, "input": texts},
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
        # OpenAI 格式: {"data": [{"embedding": [...], "index": 0}, ...]}
        # 按 index 排序确保顺序正确
        sorted_data = sorted(data["data"], key=lambda x: x["index"])
        return [item["embedding"] for item in sorted_data]
