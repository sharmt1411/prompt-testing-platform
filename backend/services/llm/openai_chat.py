"""
OpenAI Chat 格式适配器
支持所有兼容 OpenAI Chat Completions API 的服务
"""
import json
import time
from typing import AsyncGenerator, List, Optional
import httpx

from backend.services.llm.base import BaseLLMAdapter, ChatMessage, ChatResponse, ChatStats


class OpenAIChatAdapter(BaseLLMAdapter):
    """OpenAI Chat Completions API 适配器"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.base_url:
            self.base_url = "https://api.openai.com/v1"
        # 确保 base_url 不以 / 结尾
        self.base_url = self.base_url.rstrip("/")

    def _build_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _build_body(self, messages: List[ChatMessage], stream: bool = False) -> dict:
        body = {
            "model": self.model_name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": self.temperature,
            "top_p": self.top_p,
            "stream": stream,
        }
        if stream:
            body["stream_options"] = {"include_usage": True}
        return body

    async def chat(self, messages: List[ChatMessage]) -> ChatResponse:
        """非流式对话"""
        url = f"{self.base_url}/chat/completions"
        body = self._build_body(messages, stream=False)

        start_time = time.time()
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, headers=self._build_headers(), json=body)
            response.raise_for_status()

        total_time = time.time() - start_time
        data = response.json()

        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        input_tokens = usage.get("prompt_tokens", 0)
        output_tokens = usage.get("completion_tokens", 0)

        stats = ChatStats(
            first_token_time=total_time,  # 非流式无法区分首 token
            total_time=total_time,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            tokens_per_minute=self._calculate_tpm(output_tokens, total_time),
        )

        return ChatResponse(content=content, stats=stats)

    async def chat_stream(self, messages: List[ChatMessage]) -> AsyncGenerator[str, None]:
        """流式对话"""
        url = f"{self.base_url}/chat/completions"
        body = self._build_body(messages, stream=True)

        start_time = time.time()
        first_token_time = None
        output_tokens = 0
        input_tokens = 0

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST", url, headers=self._build_headers(), json=body
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue

                    data_str = line[6:].strip()
                    if data_str == "[DONE]":
                        break

                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    # 处理 usage 信息（在最后一个 chunk 中）
                    usage = data.get("usage")
                    if usage:
                        input_tokens = usage.get("prompt_tokens", 0)
                        output_tokens = usage.get("completion_tokens", output_tokens)

                    choices = data.get("choices", [])
                    if not choices:
                        continue

                    delta = choices[0].get("delta", {})
                    content = delta.get("content", "")

                    if content:
                        if first_token_time is None:
                            first_token_time = time.time() - start_time
                        yield content

        # 发送统计信息
        total_time = time.time() - start_time
        stats = ChatStats(
            first_token_time=first_token_time or total_time,
            total_time=total_time,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            tokens_per_minute=self._calculate_tpm(output_tokens, total_time),
        )
        yield f"[STATS]{json.dumps(stats.to_dict())}"
