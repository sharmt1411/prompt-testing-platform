"""
Gemini API 适配器
"""
import json
import time
import httpx
from typing import AsyncGenerator, List, Optional

from backend.services.llm.base import BaseLLMAdapter, ChatMessage, ChatResponse, ChatStats
from backend.services.llm.openai_chat import llm_req_logger

class GeminiAdapter(BaseLLMAdapter):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.base_url:
            self.base_url = "https://generativelanguage.googleapis.com/v1beta"
        self.base_url = self.base_url.rstrip("/")

    def _build_headers(self) -> dict:
        return {
            "Content-Type": "application/json",
        }

    def _build_body(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> dict:
        contents = []
        system_instruction = None

        for m in messages:
            if m.role == "system":
                # Gemini 的 system prompt 放在独立字段
                system_instruction = {"parts": [{"text": m.content}]}
                continue
            
            # Gemini role mapping: user -> user, assistant -> model
            role = "model" if m.role == "assistant" else "user"
            
            parts = []
            if m.content:
                parts.append({"text": m.content})
            if getattr(m, "tool_calls", None):
                for tc in m.tool_calls:
                    if tc.get("type") == "function":
                        args = tc["function"].get("arguments", {})
                        if isinstance(args, str):
                            try:
                                args = json.loads(args)
                            except Exception:
                                args = {}
                        parts.append({
                            "functionCall": {
                                "name": tc["function"]["name"],
                                "args": args
                            }
                        })
            # 处理 tool 返回结果
            if m.role == "tool" or m.role == "function":
                role = "user"
                func_name = getattr(m, "name", None)
                if not func_name and getattr(m, "tool_call_id", None):
                    for prev_m in messages:
                        if getattr(prev_m, "tool_calls", None):
                            for tc in prev_m.tool_calls:
                                if tc.get("id") == m.tool_call_id:
                                    func_name = tc.get("function", {}).get("name")
                                    break
                parts = [{
                    "functionResponse": {
                        "name": func_name or "unknown_function",
                        "response": {"result": m.content if m.content is not None else ""}
                    }
                }]

            if parts:
                contents.append({"role": role, "parts": parts})

        body = {
            "contents": contents,
            "generationConfig": {
                "temperature": self.temperature,
                "topP": self.top_p,
            }
        }

        if system_instruction:
            body["systemInstruction"] = system_instruction

        if tools:
            gemini_tools = []
            for t in tools:
                if t.get("type") == "function":
                    func = t["function"]
                    gemini_tools.append({
                        "name": func["name"],
                        "description": func.get("description", ""),
                        "parameters": func.get("parameters", {})
                    })
            if gemini_tools:
                body["tools"] = [{"functionDeclarations": gemini_tools}]

        return body

    def _parse_gemini_response(self, data: dict) -> tuple[str, list]:
        """解析 Gemini 返回值，提取文本和 tool_calls (转换为 OpenAI 格式以便前端统一处理)"""
        content = ""
        tool_calls = []
        
        candidates = data.get("candidates", [])
        if not candidates:
            return content, tool_calls
            
        parts = candidates[0].get("content", {}).get("parts", [])
        for i, part in enumerate(parts):
            if "text" in part:
                content += part["text"]
            if "functionCall" in part:
                func_call = part["functionCall"]
                tool_calls.append({
                    "id": f"call_{i}",
                    "type": "function",
                    "function": {
                        "name": func_call["name"],
                        "arguments": json.dumps(func_call.get("args", {}))
                    }
                })
                
        return content, tool_calls if tool_calls else None

    async def chat(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> ChatResponse:
        url = f"{self.base_url}/models/{self.model_name}:generateContent?key={self.api_key}"
        body = self._build_body(messages, tools=tools)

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

        content, tool_calls = self._parse_gemini_response(data)
        
        usage = data.get("usageMetadata", {})
        input_tokens = usage.get("promptTokenCount", 0)
        output_tokens = usage.get("candidatesTokenCount", 0)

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
            "tool_calls": tool_calls,
            "performance": stats.to_dict()
        }
        llm_req_logger.info(json.dumps(res_log, ensure_ascii=False))

        return ChatResponse(content=content, stats=stats, reasoning_content="", tool_calls=tool_calls)

    async def chat_stream(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> AsyncGenerator[str, None]:
        url = f"{self.base_url}/models/{self.model_name}:streamGenerateContent?key={self.api_key}"
        body = self._build_body(messages, tools=tools)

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

                # Gemini 返回的是一个 JSON Array 流，如: [ \n {..}, \n {..} \n ]
                # httpx 流式读取时我们需要逐块解析
                buffer = ""
                async for chunk in response.aiter_text():
                    buffer += chunk
                    
                    # 简单提取 JSON 对象（避免完整解析整个大数组）
                    # 查找 `{` 和 `}` 的平衡，或者如果是 SSE 形式（某些版本支持 alt=sse）
                    # 为简便且可靠，Gemini 默认如果是 streamGenerateContent，流是 Server-Sent Events (当添加 ?alt=sse)
                    # 我们修改 URL 强制 SSE 格式，这样解析起来和 OpenAI 一样简单。
                    # 等等，默认是 JSON array，我们先不用 alt=sse 因为某些区域可能不支持，直接解析 JSON 对象？
                    # 最好在 URL 加上 &alt=sse 
                    pass

        # 重新实现使用 alt=sse
        url = f"{self.base_url}/models/{self.model_name}:streamGenerateContent?key={self.api_key}&alt=sse"
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST", url, headers=self._build_headers(), json=body
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue

                    data_str = line[6:].strip()
                    if data_str == "[DONE]" or not data_str:
                        continue

                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    usage = data.get("usageMetadata", {})
                    if usage:
                        input_tokens = usage.get("promptTokenCount", input_tokens)
                        output_tokens = usage.get("candidatesTokenCount", output_tokens)

                    content, tool_calls = self._parse_gemini_response(data)

                    if tool_calls:
                        # 对于流式 tool calls，通常是整体一次性返回的
                        chunk_log = {
                            "type": "tool_calls_chunk",
                            "timestamp": time.time(),
                            "model": self.model_name,
                            "tool_calls": [{"index": 0, "id": tc["id"], "type": "function", "function": {"name": tc["function"]["name"], "arguments": tc["function"]["arguments"]}} for tc in tool_calls]
                        }
                        llm_req_logger.info(json.dumps(chunk_log, ensure_ascii=False))
                        
                        # 构造兼容 OpenAI 的 tool_calls chunk
                        openai_tool_calls_chunk = []
                        for i, tc in enumerate(tool_calls):
                            openai_tool_calls_chunk.append({
                                "index": i,
                                "id": tc["id"],
                                "type": "function",
                                "function": {
                                    "name": tc["function"]["name"],
                                    "arguments": tc["function"]["arguments"]
                                }
                            })
                        yield f"[TOOL_CALL_CHUNK]{json.dumps(openai_tool_calls_chunk)}"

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
