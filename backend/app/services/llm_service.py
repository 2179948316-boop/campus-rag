"""LLM 服务 - Ollama 调用与流式输出"""
import httpx
import json
from typing import AsyncGenerator, List, Dict
from app.config import get_settings

settings = get_settings()


async def chat_stream(
    messages: List[Dict[str, str]],
    model: str = None,
) -> AsyncGenerator[str, None]:
    """
    调用 Ollama 进行流式对话生成。
    逐 token 通过 SSE 格式输出。
    """
    model = model or settings.LLM_MODEL

    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {
            "temperature": 0.7,
            "top_p": 0.9,
            "num_ctx": 4096,  # 1.5B 模型上下文窗口控制
        }
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream(
            "POST",
            f"{settings.OLLAMA_BASE_URL}/api/chat",
            json=payload,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                    if "message" in data and "content" in data["message"]:
                        token = data["message"]["content"]
                        if token:
                            yield token
                    if data.get("done", False):
                        break
                except json.JSONDecodeError:
                    continue


async def chat_complete(messages: List[Dict[str, str]], model: str = None) -> str:
    """非流式调用，返回完整回复"""
    model = model or settings.LLM_MODEL

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_ctx": 4096,
                }
            }
        )
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]
