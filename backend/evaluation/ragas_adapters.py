"""RAGAS 适配器 - 将 Ollama 接入 RAGAS 评估框架

RAGAS 需要 LLM 和 Embeddings 适配器来计算 faithfulness / answer_relevancy 等指标。
这里通过 httpx 直接调用 Ollama API，无需引入 LangChain。
"""
import httpx
import asyncio
from typing import List
from app.config import get_settings

settings = get_settings()


class OllamaLLM:
    """RAGAS LLM 适配器 - Ollama"""

    def __init__(self, model: str = None, base_url: str = None):
        self.model = model or settings.LLM_MODEL
        self.base_url = base_url or settings.OLLAMA_BASE_URL

    async def agenerate(self, prompt: str, max_tokens: int = 1024) -> str:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                    "options": {"temperature": 0.0, "num_ctx": 4096},
                },
            )
            response.raise_for_status()
            return response.json()["message"]["content"]

    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        """同步接口，RAGAS 内部调用"""
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(self.agenerate(prompt, max_tokens))
        finally:
            loop.close()

    async def generate_with_prompt(self, prompt: str) -> str:
        return await self.agenerate(prompt)


class OllamaEmbeddings:
    """RAGAS Embeddings 适配器 - Ollama"""

    def __init__(self, model: str = None, base_url: str = None):
        self.model = model or settings.EMBEDDING_MODEL
        self.base_url = base_url or settings.OLLAMA_BASE_URL

    async def aembed_documents(self, texts: List[str]) -> List[List[float]]:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/api/embed",
                json={"model": self.model, "input": texts},
            )
            response.raise_for_status()
            return response.json()["embeddings"]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(self.aembed_documents(texts))
        finally:
            loop.close()

    def embed_query(self, text: str) -> List[float]:
        return self.embed_documents([text])[0]

    async def aembed_query(self, text: str) -> List[float]:
        results = await self.aembed_documents([text])
        return results[0]
