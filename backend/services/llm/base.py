"""
LLM 适配器基类
"""
from abc import ABC, abstractmethod
from typing import AsyncGenerator, List, Dict, Optional
from dataclasses import dataclass, field
import time


@dataclass
class ChatMessage:
    role: str
    content: Optional[str] = ""
    reasoning_content: Optional[str] = None
    tool_calls: Optional[list] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None


@dataclass
class ChatStats:
    """对话统计信息"""
    first_token_time: float = 0.0  # 首 token 延迟（秒）
    total_time: float = 0.0  # 总耗时（秒）
    input_tokens: int = 0
    output_tokens: int = 0
    tokens_per_minute: float = 0.0  # TPM

    def to_dict(self) -> dict:
        return {
            "first_token_time": round(self.first_token_time, 3),
            "total_time": round(self.total_time, 3),
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "tokens_per_minute": round(self.tokens_per_minute, 1),
        }


@dataclass
class ChatResponse:
    """完整对话响应"""
    content: str
    stats: ChatStats
    reasoning_content: str = ""
    tool_calls: Optional[list] = None


class BaseLLMAdapter(ABC):
    """LLM 适配器基类"""

    def __init__(
        self,
        api_key: str,
        model_name: str,
        base_url: Optional[str] = None,
        temperature: float = 1.0,
        top_p: float = 1.0,
        thinking: bool = False,
        thinking_off_param: str = "unknown",
        thinking_on_param: str = "unknown",
    ):
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = base_url
        self.temperature = temperature
        self.top_p = top_p
        self.thinking = thinking
        self.thinking_off_param = thinking_off_param
        self.thinking_on_param = thinking_on_param

    @abstractmethod
    async def chat(self, messages: List[ChatMessage], tools: Optional[List[Dict]] = None) -> ChatResponse:
        """非流式对话"""
        pass

    @abstractmethod
    async def chat_stream(self, messages: List[ChatMessage], tools: Optional[List[Dict]] = None) -> AsyncGenerator[str, None]:
        """
        流式对话，yield 每个 token 片段。
        最后 yield 一个 JSON 格式的统计信息（以 [STATS] 前缀标记）。
        """
        pass

    def _calculate_tpm(self, output_tokens: int, total_time: float) -> float:
        """计算 TPM"""
        if total_time <= 0:
            return 0.0
        return (output_tokens / total_time) * 60
