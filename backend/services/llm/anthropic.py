"""
Anthropic API 适配器
"""
import json
import time
import httpx
from typing import AsyncGenerator, List, Optional

from backend.services.llm.base import BaseLLMAdapter, ChatMessage, ChatResponse, ChatStats
from backend.services.llm.openai_chat import llm_req_logger, parse_and_log_error


class AnthropicAdapter(BaseLLMAdapter):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.base_url:
            self.base_url = "https://api.anthropic.com/v1"
        self.base_url = self.base_url.rstrip("/")

    def _build_headers(self) -> dict:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

    def _build_body(self, messages: List[ChatMessage], stream: bool = False, tools: Optional[List[dict]] = None) -> dict:
        anthropic_messages = []
        system_prompt = ""

        for m in messages:
            if m.role == "system":
                system_prompt = m.content
                continue
            
            # 角色映射转换
            role = m.role if m.role in ["user", "assistant"] else "user"
            
            content_blocks = []
            if m.content:
                content_blocks.append({"type": "text", "text": m.content})
            
            if getattr(m, "tool_calls", None):
                for tc in m.tool_calls:
                    if tc.get("type") == "function":
                        inp = tc["function"].get("arguments", {})
                        if isinstance(inp, str):
                            try:
                                inp = json.loads(inp)
                            except Exception:
                                inp = {}
                        content_blocks.append({
                            "type": "tool_use",
                            "id": tc.get("id", ""),
                            "name": tc["function"]["name"],
                            "input": inp
                        })
            
            if m.role == "tool" or m.role == "function":
                content_blocks.append({
                    "type": "tool_result",
                    "tool_use_id": getattr(m, "tool_call_id", ""),
                    "content": m.content if m.content is not None else ""
                })

            anthropic_messages.append({"role": role, "content": content_blocks})

        body = {
            "model": self.model_name,
            "messages": anthropic_messages,
            "max_tokens": 8192,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "stream": stream,
        }

        if system_prompt:
            body["system"] = system_prompt

        if tools:
            anthropic_tools = []
            for t in tools:
                if t.get("type") == "function":
                    func = t["function"]
                    anthropic_tools.append({
                        "name": func["name"],
                        "description": func.get("description", ""),
                        "input_schema": func.get("parameters", {"type": "object", "properties": {}})
                    })
            if anthropic_tools:
                body["tools"] = anthropic_tools

        param = self.thinking_on_param if self.thinking else self.thinking_off_param
        if param == "thinking_object":
            if self.thinking:
                body["thinking"] = {"type": "enabled", "budget_tokens": 4096}
            else:
                body["thinking"] = {"type": "disabled"}

        return self._apply_extra_params(body)

    async def chat(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> ChatResponse:
        url = f"{self.base_url}/messages"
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
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(url, headers=self._build_headers(), json=body)
                if response.status_code >= 400:
                    formatted_err = parse_and_log_error(
                        url=url, model=self.model_name, status_code=response.status_code,
                        error_text=response.text, stream=False
                    )
                    raise RuntimeError(formatted_err)
        except httpx.RequestError as e:
            formatted_err = parse_and_log_error(
                url=url, model=self.model_name, status_code=None,
                error_text=f"网络连接异常 ({type(e).__name__}): {str(e)}", stream=False
            )
            raise RuntimeError(formatted_err)

        total_time = time.time() - start_time
        data = response.json()

        content = ""
        tool_calls = []
        
        for block in data.get("content", []):
            if block["type"] == "text":
                content += block["text"]
            elif block["type"] == "tool_use":
                tool_calls.append({
                    "id": block["id"],
                    "type": "function",
                    "function": {
                        "name": block["name"],
                        "arguments": json.dumps(block["input"])
                    }
                })

        usage = data.get("usage", {})
        input_tokens = usage.get("input_tokens", 0)
        output_tokens = usage.get("output_tokens", 0)

        stats = ChatStats(
            first_token_time=total_time,
            total_time=total_time,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            tokens_per_minute=self._calculate_tpm(output_tokens, total_time),
        )

        res_log = {
            "type": "response",
            "timestamp": time.time(),
            "model": self.model_name,
            "stream": False,
            "response_content": content,
            "tool_calls": tool_calls if tool_calls else None,
            "performance": stats.to_dict()
        }
        llm_req_logger.info(json.dumps(res_log, ensure_ascii=False))

        return ChatResponse(content=content, stats=stats, reasoning_content="", tool_calls=tool_calls if tool_calls else None)

    async def chat_stream(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> AsyncGenerator[str, None]:
        url = f"{self.base_url}/messages"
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
        
        current_tool_call = None
        current_tool_args = ""

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST", url, headers=self._build_headers(), json=body
                ) as response:
                    if response.status_code >= 400:
                        err_bytes = await response.aread()
                        err_text = err_bytes.decode("utf-8", errors="replace")
                        formatted_err = parse_and_log_error(
                            url=url, model=self.model_name, status_code=response.status_code,
                            error_text=err_text, stream=True
                        )
                        raise RuntimeError(formatted_err)

                    async for line in response.aiter_lines():
                        if not line.startswith("data: "):
                            continue

                        data_str = line[6:].strip()
                        if not data_str:
                            continue

                        try:
                            data = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue

                        event_type = data.get("type")

                        if event_type == "message_start":
                            message = data.get("message", {})
                            usage = message.get("usage", {})
                            input_tokens = usage.get("input_tokens", input_tokens)

                        elif event_type == "content_block_start":
                            block = data.get("content_block", {})
                            if block.get("type") == "tool_use":
                                current_tool_call = {
                                    "index": data.get("index", 0),
                                    "id": block.get("id", ""),
                                    "type": "function",
                                    "function": {
                                        "name": block.get("name", ""),
                                        "arguments": ""
                                    }
                                }
                                current_tool_args = ""
                                yield f"[TOOL_CALL_CHUNK]{json.dumps([current_tool_call])}"

                        elif event_type == "content_block_delta":
                            delta = data.get("delta", {})
                            delta_type = delta.get("type")

                            if delta_type == "text_delta":
                                text = delta.get("text", "")
                                if text:
                                    if first_token_time is None:
                                        first_token_time = time.time() - start_time
                                    
                                    chunk_log = {
                                        "type": "response_chunk",
                                        "timestamp": time.time(),
                                        "model": self.model_name,
                                        "content": text
                                    }
                                    llm_req_logger.info(json.dumps(chunk_log, ensure_ascii=False))
                                    
                                    yield text

                            elif delta_type == "input_json_delta":
                                partial_json = delta.get("partial_json", "")
                                current_tool_args += partial_json
                                chunk = {
                                    "index": data.get("index", 0),
                                    "function": {
                                        "arguments": partial_json
                                    }
                                }
                                yield f"[TOOL_CALL_CHUNK]{json.dumps([chunk])}"

                        elif event_type == "message_delta":
                            usage = data.get("usage", {})
                            output_tokens = usage.get("output_tokens", output_tokens)
        except httpx.RequestError as e:
            formatted_err = parse_and_log_error(
                url=url, model=self.model_name, status_code=None,
                error_text=f"网络流式请求失败 ({type(e).__name__}): {str(e)}", stream=True
            )
            raise RuntimeError(formatted_err)

        total_time = time.time() - start_time
        stats = ChatStats(
            first_token_time=first_token_time or total_time,
            total_time=total_time,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            tokens_per_minute=self._calculate_tpm(output_tokens, total_time),
        )
        
        done_log = {
            "type": "response_done",
            "timestamp": time.time(),
            "model": self.model_name,
            "stream": True,
            "performance": stats.to_dict()
        }
        llm_req_logger.info(json.dumps(done_log, ensure_ascii=False))
        
        yield f"[STATS]{json.dumps(stats.to_dict())}"
