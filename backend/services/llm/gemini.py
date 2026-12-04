"""
Gemini API 适配器
默认使用新版 Gemini Interactions API（REST, Api-Revision: 2026-05-20），
同时保留 GeminiLegacyAdapter 以兼容旧版 :generateContent 接口。
"""
import json
import time
import httpx
from typing import AsyncGenerator, List, Optional

from backend.services.llm.base import BaseLLMAdapter, ChatMessage, ChatResponse, ChatStats
from backend.services.llm.openai_chat import llm_req_logger, parse_and_log_error

DEFAULT_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
DEFAULT_LEGACY_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
INTERACTIONS_API_REVISION = "2026-05-20"


def _resolve_interactions_url(base_url: Optional[str]) -> str:
    """规范化 Interactions API URL，兼容填到 /v1beta 或直接填到 /v1beta/interactions"""
    if not base_url:
        return DEFAULT_INTERACTIONS_URL
    cleaned = base_url.strip().rstrip("/")
    if not cleaned:
        return DEFAULT_INTERACTIONS_URL
    if cleaned.endswith("/interactions"):
        return cleaned
    return f"{cleaned}/interactions"


def _extract_text_from_contents(contents) -> str:
    """从 Interactions API 的 content/summary 列表中提取纯文本"""
    if not contents:
        return ""
    if isinstance(contents, str):
        return contents
    parts = []
    if isinstance(contents, list):
        for item in contents:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                if item.get("type") == "text" or "text" in item:
                    text = item.get("text")
                    if text:
                        parts.append(text)
    elif isinstance(contents, dict):
        text = contents.get("text")
        if text:
            parts.append(text)
    return "".join(parts)


class GeminiAdapter(BaseLLMAdapter):
    """Gemini Interactions API 适配器（推荐默认接口，支持 Gemini 4 / 3.x / 2.5 等模型）"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.interactions_url = _resolve_interactions_url(self.base_url)

    def _build_headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
            "Api-Revision": INTERACTIONS_API_REVISION,
        }

    def _supports_minimal_thinking(self) -> bool:
        """Gemini 4 和 gemini-3.8-flash 不支持 minimal，最低为 low；3.5/3.6 flash/lite 支持 minimal"""
        name = (self.model_name or "").lower()
        if name.startswith("gemini-4") or "gemini-3.8-flash" in name:
            return False
        if any(k in name for k in ("gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-3-flash")):
            return True
        return False

    def _supports_thinking_level(self) -> bool:
        """支持 thinking_level 的主流 Gemini 3 / 4 模型"""
        name = (self.model_name or "").lower()
        return name.startswith("gemini-4") or name.startswith("gemini-3")

    def _build_body(
        self,
        messages: List[ChatMessage],
        stream: bool = False,
        tools: Optional[List[dict]] = None,
    ) -> dict:
        system_parts: List[str] = []
        steps: List[dict] = []

        # 记录 tool_call_id -> function name 映射，方便还原 function_result
        call_id_to_name = {}
        for m in messages:
            if getattr(m, "tool_calls", None):
                for tc in m.tool_calls:
                    if isinstance(tc, dict) and tc.get("id"):
                        fn_name = tc.get("function", {}).get("name")
                        if fn_name:
                            call_id_to_name[tc["id"]] = fn_name

        for idx, m in enumerate(messages):
            if m.role == "system":
                if m.content:
                    system_parts.append(m.content)
                continue

            if m.role == "user":
                steps.append({
                    "type": "user_input",
                    "content": [{"type": "text", "text": m.content or ""}],
                })
                continue

            if m.role == "assistant":
                if m.content:
                    steps.append({
                        "type": "model_output",
                        "content": [{"type": "text", "text": m.content}],
                    })
                if getattr(m, "tool_calls", None):
                    for tc_i, tc in enumerate(m.tool_calls):
                        if tc.get("type") == "function":
                            func = tc.get("function", {})
                            args = func.get("arguments", {})
                            if isinstance(args, str):
                                try:
                                    args = json.loads(args)
                                except Exception:
                                    args = {}
                            if not isinstance(args, dict):
                                args = {}
                            steps.append({
                                "type": "function_call",
                                "id": tc.get("id") or f"call_{idx}_{tc_i}",
                                "name": func.get("name", "unknown_function"),
                                "arguments": args,
                            })
                continue

            if m.role in ("tool", "function"):
                call_id = getattr(m, "tool_call_id", None) or f"call_{idx}"
                func_name = getattr(m, "name", None) or call_id_to_name.get(call_id) or "unknown_function"
                steps.append({
                    "type": "function_result",
                    "call_id": call_id,
                    "name": func_name,
                    "result": [{"type": "text", "text": m.content if m.content is not None else ""}],
                })

        generation_config: dict = {
            "temperature": self.temperature,
            "top_p": self.top_p,
        }

        # 思考参数控制
        if self.thinking:
            generation_config["thinking_summaries"] = "auto"
            if self.thinking_on_param in ("low", "medium", "high", "xhigh"):
                generation_config["thinking_level"] = self.thinking_on_param
        else:
            generation_config["thinking_summaries"] = "none"
            if self.thinking_off_param in ("minimal", "low", "medium"):
                generation_config["thinking_level"] = self.thinking_off_param
            elif self._supports_thinking_level():
                generation_config["thinking_level"] = "minimal" if self._supports_minimal_thinking() else "low"

        body: dict = {
            "model": self.model_name,
            "store": False,
            "input": steps,
            "generation_config": generation_config,
        }

        if stream:
            body["stream"] = True

        if system_parts:
            body["system_instruction"] = "\n\n".join(system_parts)

        if tools:
            interactions_tools = []
            for t in tools:
                if t.get("type") == "function":
                    func = t["function"]
                    tool_def = {
                        "type": "function",
                        "name": func["name"],
                        "description": func.get("description", ""),
                    }
                    if func.get("parameters"):
                        tool_def["parameters"] = func["parameters"]
                    interactions_tools.append(tool_def)
            if interactions_tools:
                body["tools"] = interactions_tools

        return self._apply_extra_params(body)

    def _parse_interaction_response(self, data: dict) -> tuple[str, str, Optional[list]]:
        """解析非流式 Interaction 响应，提取正文、思考摘要和 tool_calls"""
        content_parts: List[str] = []
        reasoning_parts: List[str] = []
        tool_calls: List[dict] = []

        steps = data.get("steps") or []
        for i, step in enumerate(steps):
            if not isinstance(step, dict):
                continue
            step_type = step.get("type")
            if step_type == "thought":
                summary_text = _extract_text_from_contents(step.get("summary"))
                if summary_text:
                    reasoning_parts.append(summary_text)
            elif step_type == "model_output":
                text = _extract_text_from_contents(step.get("content"))
                if text:
                    content_parts.append(text)
            elif step_type == "function_call":
                args = step.get("arguments", {})
                if not isinstance(args, str):
                    args_str = json.dumps(args, ensure_ascii=False)
                else:
                    args_str = args
                tool_calls.append({
                    "id": step.get("id") or f"call_{i}",
                    "type": "function",
                    "function": {
                        "name": step.get("name", ""),
                        "arguments": args_str,
                    },
                })

        content = "".join(content_parts)
        if not content and data.get("output_text"):
            content = data["output_text"]
        reasoning_content = "".join(reasoning_parts)

        return content, reasoning_content, (tool_calls if tool_calls else None)

    async def chat(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> ChatResponse:
        url = self.interactions_url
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
            async with httpx.AsyncClient(timeout=180.0) as client:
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

        if data.get("status") == "failed":
            errors = data.get("errors") or []
            err_msg = errors[0].get("message", "Interaction failed") if errors and isinstance(errors[0], dict) else "Interaction failed"
            raise RuntimeError(err_msg)

        content, reasoning_content, tool_calls = self._parse_interaction_response(data)

        usage = data.get("usage") or {}
        input_tokens = usage.get("total_input_tokens", 0) or 0
        raw_output_tokens = usage.get("total_output_tokens", 0) or 0
        thought_tokens = usage.get("total_thought_tokens", 0) or 0
        output_tokens = raw_output_tokens + thought_tokens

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
            "reasoning_content": reasoning_content,
            "tool_calls": tool_calls,
            "performance": stats.to_dict(),
        }
        llm_req_logger.info(json.dumps(res_log, ensure_ascii=False))

        return ChatResponse(
            content=content,
            stats=stats,
            reasoning_content=reasoning_content,
            tool_calls=tool_calls,
        )

    async def chat_stream(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> AsyncGenerator[str, None]:
        sep = "&" if "?" in self.interactions_url else "?"
        url = f"{self.interactions_url}{sep}alt=sse"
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

        # 追踪流式 function_call 步骤：step_index -> {tool_idx, id, name, initial_args, sent_delta}
        active_func_calls: dict[int, dict] = {}
        next_tool_idx = 0

        try:
            async with httpx.AsyncClient(timeout=180.0) as client:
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
                        if not line.startswith("data:"):
                            continue

                        data_str = line[5:].strip()
                        if not data_str or data_str == "[DONE]":
                            continue

                        try:
                            event = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue

                        event_type = event.get("event_type", "")

                        if event_type == "error":
                            err_obj = event.get("error") or {}
                            err_msg = err_obj.get("message") if isinstance(err_obj, dict) else str(err_obj)
                            formatted_err = parse_and_log_error(
                                url=url, model=self.model_name, status_code=None,
                                error_text=json.dumps(event, ensure_ascii=False), stream=True
                            )
                            raise RuntimeError(err_msg or formatted_err)

                        elif event_type == "step.start":
                            step = event.get("step") or {}
                            step_index = event.get("index", 0)
                            if step.get("type") == "function_call":
                                fc_info = {
                                    "tool_idx": next_tool_idx,
                                    "id": step.get("id") or f"call_{next_tool_idx}",
                                    "name": step.get("name", ""),
                                    "initial_args": step.get("arguments"),
                                    "sent_delta": False,
                                }
                                active_func_calls[step_index] = fc_info
                                next_tool_idx += 1

                        elif event_type == "step.delta":
                            step_index = event.get("index", 0)
                            delta = event.get("delta") or {}
                            delta_type = delta.get("type", "")

                            if delta_type == "text":
                                text = delta.get("text", "")
                                if text:
                                    if first_token_time is None:
                                        first_token_time = time.time() - start_time
                                    chunk_log = {
                                        "type": "response_chunk",
                                        "timestamp": time.time(),
                                        "model": self.model_name,
                                        "content": text,
                                    }
                                    llm_req_logger.info(json.dumps(chunk_log, ensure_ascii=False))
                                    yield text

                            elif delta_type == "thought_summary":
                                thought_text = _extract_text_from_contents(delta.get("content")) or delta.get("text", "")
                                if thought_text:
                                    if first_token_time is None:
                                        first_token_time = time.time() - start_time
                                    yield f"[REASONING]{thought_text}"

                            elif delta_type == "arguments_delta":
                                arg_chunk = delta.get("arguments", "")
                                fc_info = active_func_calls.get(step_index)
                                if fc_info is not None:
                                    first_chunk = not fc_info["sent_delta"]
                                    fc_info["sent_delta"] = True
                                    chunk_payload = [{
                                        "index": fc_info["tool_idx"],
                                        "id": fc_info["id"] if first_chunk else None,
                                        "type": "function" if first_chunk else None,
                                        "function": {
                                            "name": fc_info["name"] if first_chunk else "",
                                            "arguments": arg_chunk,
                                        },
                                    }]
                                    yield f"[TOOL_CALL_CHUNK]{json.dumps(chunk_payload, ensure_ascii=False)}"

                        elif event_type == "step.stop":
                            step_index = event.get("index", 0)
                            fc_info = active_func_calls.pop(step_index, None)
                            if fc_info is not None and not fc_info["sent_delta"]:
                                args = fc_info.get("initial_args") or {}
                                args_str = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
                                chunk_payload = [{
                                    "index": fc_info["tool_idx"],
                                    "id": fc_info["id"],
                                    "type": "function",
                                    "function": {
                                        "name": fc_info["name"],
                                        "arguments": args_str,
                                    },
                                }]
                                yield f"[TOOL_CALL_CHUNK]{json.dumps(chunk_payload, ensure_ascii=False)}"

                            usage = event.get("usage") or event.get("step_usage") or {}
                            if usage:
                                input_tokens = usage.get("total_input_tokens", input_tokens) or input_tokens
                                total_out = (usage.get("total_output_tokens", 0) or 0) + (usage.get("total_thought_tokens", 0) or 0)
                                if total_out:
                                    output_tokens = total_out

                        elif event_type == "interaction.completed":
                            interaction = event.get("interaction") or {}
                            usage = interaction.get("usage") or {}
                            if usage:
                                input_tokens = usage.get("total_input_tokens", input_tokens) or input_tokens
                                total_out = (usage.get("total_output_tokens", 0) or 0) + (usage.get("total_thought_tokens", 0) or 0)
                                if total_out:
                                    output_tokens = total_out
                            if interaction.get("status") == "failed":
                                raise RuntimeError("Gemini interaction failed")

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
            "performance": stats.to_dict(),
        }
        llm_req_logger.info(json.dumps(done_log, ensure_ascii=False))

        yield f"[STATS]{json.dumps(stats.to_dict())}"


class GeminiLegacyAdapter(BaseLLMAdapter):
    """旧版 Gemini generateContent / streamGenerateContent 适配器（保留兼容）"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.base_url:
            self.base_url = DEFAULT_LEGACY_BASE_URL
        self.base_url = self.base_url.rstrip("/")
        if self.base_url.endswith("/interactions"):
            self.base_url = self.base_url[:-len("/interactions")]

    def _build_headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

    def _build_body(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> dict:
        contents = []
        system_instruction = None

        for m in messages:
            if m.role == "system":
                system_instruction = {"parts": [{"text": m.content}]}
                continue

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
                                "args": args,
                            }
                        })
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
                        "response": {"result": m.content if m.content is not None else ""},
                    }
                }]

            if parts:
                contents.append({"role": role, "parts": parts})

        body = {
            "contents": contents,
            "generationConfig": {
                "temperature": self.temperature,
                "topP": self.top_p,
            },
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
                        "parameters": func.get("parameters", {}),
                    })
            if gemini_tools:
                body["tools"] = [{"functionDeclarations": gemini_tools}]

        return self._apply_extra_params(body)

    def _parse_gemini_response(self, data: dict) -> tuple[str, Optional[list]]:
        content = ""
        tool_calls = []

        candidates = data.get("candidates", [])
        if not candidates:
            return content, None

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
                        "arguments": json.dumps(func_call.get("args", {})),
                    },
                })

        return content, tool_calls if tool_calls else None

    async def chat(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> ChatResponse:
        url = f"{self.base_url}/models/{self.model_name}:generateContent"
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
            "performance": stats.to_dict(),
        }
        llm_req_logger.info(json.dumps(res_log, ensure_ascii=False))

        return ChatResponse(content=content, stats=stats, reasoning_content="", tool_calls=tool_calls)

    async def chat_stream(self, messages: List[ChatMessage], tools: Optional[List[dict]] = None) -> AsyncGenerator[str, None]:
        url = f"{self.base_url}/models/{self.model_name}:streamGenerateContent?alt=sse"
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
                            openai_tool_calls_chunk = []
                            for i, tc in enumerate(tool_calls):
                                openai_tool_calls_chunk.append({
                                    "index": i,
                                    "id": tc["id"],
                                    "type": "function",
                                    "function": {
                                        "name": tc["function"]["name"],
                                        "arguments": tc["function"]["arguments"],
                                    },
                                })
                            yield f"[TOOL_CALL_CHUNK]{json.dumps(openai_tool_calls_chunk)}"

                        if content:
                            if first_token_time is None:
                                first_token_time = time.time() - start_time

                            chunk_log = {
                                "type": "response_chunk",
                                "timestamp": time.time(),
                                "model": self.model_name,
                                "content": content,
                            }
                            llm_req_logger.info(json.dumps(chunk_log, ensure_ascii=False))

                            yield content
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
            "performance": stats.to_dict(),
        }
        llm_req_logger.info(json.dumps(done_log, ensure_ascii=False))

        yield f"[STATS]{json.dumps(stats.to_dict())}"
