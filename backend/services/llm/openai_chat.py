"""
OpenAI Chat 格式适配器
支持所有兼容 OpenAI Chat Completions API 的服务
"""
import json
import time
import os
import logging
from logging.handlers import RotatingFileHandler
from typing import AsyncGenerator, List, Optional
import httpx

from backend.services.llm.base import BaseLLMAdapter, ChatMessage, ChatResponse, ChatStats
from config import DATA_DIR

# 初始化请求日志记录器
llm_req_logger = logging.getLogger("llm_requests")
llm_req_logger.setLevel(logging.INFO)
if not llm_req_logger.handlers:
    os.makedirs(DATA_DIR, exist_ok=True)
    log_file = os.path.join(DATA_DIR, "llm_requests.log")
    handler = RotatingFileHandler(log_file, maxBytes=10*1024*1024, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    llm_req_logger.addHandler(handler)
    llm_req_logger.propagate = False


def _extract_reasoning(target_dict: dict) -> str:
    """从 response message 或 delta 节点中提取思考过程文本（兼容 OpenRouter, DeepSeek, Anthropic 等多字段名）"""
    if not isinstance(target_dict, dict):
        return ""
    val = target_dict.get("reasoning_content") or target_dict.get("reasoning") or target_dict.get("thinking")
    if not val:
        return ""
    if isinstance(val, str):
        return val
    elif isinstance(val, dict):
        return val.get("text") or val.get("content") or json.dumps(val, ensure_ascii=False)
    elif isinstance(val, list):
        parts = []
        for item in val:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                parts.append(item.get("text") or item.get("content") or "")
        return "".join(parts)
    return str(val)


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

    def _build_body(self, messages: List[ChatMessage], stream: bool = False, tools: Optional[List[dict]] = None) -> dict:
        msgs_payload = []
        for m in messages:
            msg_dict = {"role": m.role, "content": m.content}
            if getattr(m, "reasoning_content", None):
                msg_dict["reasoning_content"] = m.reasoning_content
            if getattr(m, "tool_calls", None):
                msg_dict["tool_calls"] = m.tool_calls
            if getattr(m, "tool_call_id", None):
                msg_dict["tool_call_id"] = m.tool_call_id
            if getattr(m, "name", None):
                msg_dict["name"] = m.name
            msgs_payload.append(msg_dict)

        body = {
            "model": self.model_name,
            "messages": msgs_payload,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "stream": stream,
        }
        
        # ─── 思考参数构建（基于检测结果）───
        # thinking_on_param / thinking_off_param 决定下发哪种参数格式
        # unknown: 尚未检测，安全起见不发任何参数
        # none: 已检测，无法通过参数控制，不发
        param = self.thinking_on_param if self.thinking else self.thinking_off_param
        if param == "thinking_object":
            state = "enabled" if self.thinking else "disabled"
            body["thinking"] = {"type": state}
        elif param == "enable_thinking_bool":
            body["enable_thinking"] = self.thinking
        elif param == "chat_template_kwargs":
            body["chat_template_kwargs"] = {"enable_thinking": self.thinking}
        elif param == "reasoning_object":
            body["reasoning"] = {"enabled": self.thinking}
        # param == "none" / "unknown" → 不发任何控制参数
            
        if stream:
            body["stream_options"] = {"include_usage": True}
            
        print(f"DEBUG _build_body: tools param is {tools}")
        if tools:
            body["tools"] = tools
            print(f"DEBUG _build_body: added tools to body: {body['tools']}")
            
        return body

    async def chat(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> ChatResponse:
        """非流式对话"""
        url = f"{self.base_url}/chat/completions"
        body = self._build_body(messages, stream=False, tools=tools)

        req_log = {
            "type": "request",
            "timestamp": time.time(),
            "url": url,
            "model": self.model_name,
            "stream": False,
            "request_body": body,
        }
        llm_req_logger.info(json.dumps(req_log, ensure_ascii=False))

        start_time = time.time()
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, headers=self._build_headers(), json=body)
            response.raise_for_status()

        total_time = time.time() - start_time
        data = response.json()

        msg_obj = data.get("choices", [{}])[0].get("message", {})
        content = msg_obj.get("content", "")
        reasoning_content = _extract_reasoning(msg_obj)
        tool_calls = msg_obj.get("tool_calls", None)
        if content is None:
            content = ""
            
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

        print(f"\n{'='*40}")
        print(f"[非流式完成] Model: {self.model_name}")
        print(f"总耗时: {stats.total_time:.2f}s")
        print(f"TPM: {stats.tokens_per_minute}")
        print(f"{'='*40}\n")
        
        res_log = {
            "type": "response",
            "timestamp": time.time(),
            "model": self.model_name,
            "stream": False,
            "response_content": content,
            "reasoning_content": reasoning_content,
            "performance": stats.to_dict()
        }
        llm_req_logger.info(json.dumps(res_log, ensure_ascii=False))

        return ChatResponse(content=content, stats=stats, reasoning_content=reasoning_content, tool_calls=tool_calls)

    async def chat_stream(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> AsyncGenerator[str, None]:
        """流式对话"""
        url = f"{self.base_url}/chat/completions"
        body = self._build_body(messages, stream=True, tools=tools)

        req_log = {
            "type": "request",
            "timestamp": time.time(),
            "url": url,
            "model": self.model_name,
            "stream": True,
            "request_body": body,
        }
        llm_req_logger.info(json.dumps(req_log, ensure_ascii=False))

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
                    reasoning_content = _extract_reasoning(delta)
                    tool_calls_chunk = delta.get("tool_calls")

                    if tool_calls_chunk:
                        chunk_log = {
                            "type": "tool_calls_chunk",
                            "timestamp": time.time(),
                            "model": self.model_name,
                            "tool_calls": tool_calls_chunk
                        }
                        llm_req_logger.info(json.dumps(chunk_log, ensure_ascii=False))
                        yield f"[TOOL_CALL_CHUNK]{json.dumps(tool_calls_chunk)}"

                    if reasoning_content:
                        if first_token_time is None:
                            first_token_time = time.time() - start_time
                        
                        chunk_log = {
                            "type": "reasoning_chunk",
                            "timestamp": time.time(),
                            "model": self.model_name,
                            "reasoning_content": reasoning_content
                        }
                        llm_req_logger.info(json.dumps(chunk_log, ensure_ascii=False))
                        
                        yield f"[REASONING]{reasoning_content}"

                    if content:
                        if first_token_time is None:
                            first_token_time = time.time() - start_time
                        
                        chunk_log = {
                            "type": "response_chunk",
                            "timestamp": time.time(),
                            "model": self.model_name,
                            "content": content
                        }
                        llm_req_logger.info(json.dumps(chunk_log, ensure_ascii=False))
                        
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
        
        print(f"\n{'='*40}")
        print(f"[流式完成] Model: {self.model_name}")
        print(f"首Token耗时: {stats.first_token_time:.2f}s")
        print(f"总耗时: {stats.total_time:.2f}s")
        print(f"TPM: {stats.tokens_per_minute}")
        print(f"{'='*40}\n")
        
        done_log = {
            "type": "response_done",
            "timestamp": time.time(),
            "model": self.model_name,
            "stream": True,
            "performance": stats.to_dict()
        }
        llm_req_logger.info(json.dumps(done_log, ensure_ascii=False))
        
        yield f"[STATS]{json.dumps(stats.to_dict())}"
