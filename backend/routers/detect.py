"""
思考参数兼容性检测路由
"""
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
import aiosqlite

from backend.database import get_db
from backend.utils.crypto import decrypt_key
from backend.utils.auth import get_current_user

router = APIRouter(prefix="/api/detect", tags=["Detect"])

TEST_PROMPT = "11.1*0.991=?"
MAX_TOKENS = 100


class DetectThinkingRequest(BaseModel):
    api_key_id: str
    model_name: str
    api_format: Optional[str] = None


class StepResult(BaseModel):
    status: int
    has_reasoning: bool
    error: Optional[str] = None


class DetectThinkingResponse(BaseModel):
    thinking_default: str   # on / off
    thinking_off_param: str # none / thinking_object / enable_thinking_bool / chat_template_kwargs / reasoning_object / unknown
    thinking_on_param: str  # none / thinking_object / enable_thinking_bool / chat_template_kwargs / reasoning_object / unknown
    details: dict


async def _probe(
    url: str,
    headers: dict,
    model_name: str,
    extra_params: dict,
) -> StepResult:
    """发送一次探测请求，返回是否有 reasoning_content。"""
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": TEST_PROMPT}],
        "max_tokens": MAX_TOKENS,
        **extra_params,
    }
    try:
        async with httpx.AsyncClient(timeout=40.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
        status = resp.status_code
        if status != 200:
            body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            err = body.get("error", {}).get("message", f"HTTP {status}")
            return StepResult(status=status, has_reasoning=False, error=err)

        data = resp.json()
        message = data.get("choices", [{}])[0].get("message", {})
        content = message.get("content", "") or ""
        reasoning = (
            message.get("reasoning_content")
            or message.get("reasoning")
            or message.get("thinking")
            or ""
        )
        if isinstance(reasoning, dict):
            reasoning = reasoning.get("text") or reasoning.get("content") or ""
        elif isinstance(reasoning, list):
            reasoning = "".join([i.get("text", "") if isinstance(i, dict) else str(i) for i in reasoning])
        has_reasoning = bool(reasoning) or "<think>" in content
        return StepResult(status=200, has_reasoning=has_reasoning)
    except Exception as e:
        return StepResult(status=0, has_reasoning=False, error=str(e))


@router.post("/thinking", response_model=DetectThinkingResponse)
async def detect_thinking(data: DetectThinkingRequest, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """
    自动检测模型对思考参数的支持情况。
    
    ⚠️ 注意：此操作会向模型 API 发送最多 5 次真实请求，可能产生少量 Token 费用。
    
    检测流程：
    1. 不带参数 → 探测默认状态 (thinking_default)
    2. 如果默认 ON：分别测试四种「关闭」参数 (thinking_object, enable_thinking_bool, chat_template_kwargs, reasoning_object)
    3. 如果默认 OFF：分别测试四种「开启」参数 (thinking_object, enable_thinking_bool, chat_template_kwargs, reasoning_object)
    """
    # 获取 API Key
    cursor = await db.execute("SELECT * FROM api_keys WHERE id = ? AND (user_id = ? OR is_shared = 1)", (data.api_key_id, current_user["id"]))
    key_row = await cursor.fetchone()
    if not key_row:
        raise HTTPException(status_code=404, detail="API Key 不存在或无权限")

    api_key = decrypt_key(key_row["encrypted_key"])
    is_gemini = (
        (data.api_format in ("gemini", "gemini_interactions"))
        or (data.api_format is None and key_row["provider"] == "gemini")
    )

    if is_gemini:
        from backend.services.llm.gemini import _resolve_interactions_url, INTERACTIONS_API_REVISION
        gemini_url = _resolve_interactions_url(key_row["base_url"])
        gemini_headers = {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
            "Api-Revision": INTERACTIONS_API_REVISION,
        }
        try:
            async with httpx.AsyncClient(timeout=40.0) as client:
                resp = await client.post(
                    gemini_url,
                    headers=gemini_headers,
                    json={
                        "model": data.model_name,
                        "store": False,
                        "input": [{"type": "user_input", "content": [{"type": "text", "text": TEST_PROMPT}]}],
                        "generation_config": {"max_output_tokens": MAX_TOKENS, "thinking_summaries": "auto"},
                    },
                )
            if resp.status_code != 200:
                err_msg = f"HTTP {resp.status_code}"
                try:
                    ej = resp.json()
                    if isinstance(ej, list) and ej and isinstance(ej[0], dict):
                        ej = ej[0]
                    if isinstance(ej, dict):
                        err_msg = ej.get("error", {}).get("message", err_msg)
                except Exception:
                    pass
                raise HTTPException(status_code=502, detail=f"Gemini 模型请求失败: {err_msg}")
            resp_data = resp.json()
            has_thought = any(
                isinstance(s, dict) and s.get("type") == "thought"
                for s in (resp_data.get("steps") or [])
            )
            model_lower = data.model_name.lower()
            is_g4_or_38 = model_lower.startswith("gemini-4") or "gemini-3.8-flash" in model_lower
            off_param = "low" if is_g4_or_38 else "minimal"
            return DetectThinkingResponse(
                thinking_default="on" if has_thought else "off",
                thinking_off_param=off_param,
                thinking_on_param="high",
                details={
                    "step1": {"desc": "Gemini Interactions API 默认探测", "status": 200, "has_reasoning": has_thought, "error": None},
                },
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Gemini 模型探测异常: {str(e)}")

    base_url = (key_row["base_url"] or "https://api.openai.com/v1").rstrip("/")
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    details = {}

    # ─── Step 1: 默认状态（无附加参数）───
    step1 = await _probe(url, headers, data.model_name, {})
    details["step1"] = {"desc": "无参数默认请求", "status": step1.status, "has_reasoning": step1.has_reasoning, "error": step1.error}

    if step1.status != 200:
        raise HTTPException(status_code=502, detail=f"模型请求失败（Step1）: {step1.error}")

    thinking_default = "on" if step1.has_reasoning else "off"
    thinking_off_param = "unknown"
    thinking_on_param = "unknown"

    if thinking_default == "on":
        # ─── Step 2: 尝试用 thinking 对象格式关闭 ───
        step2 = await _probe(url, headers, data.model_name, {"thinking": {"type": "disabled"}})
        details["step2"] = {"desc": "thinking对象格式关闭", "status": step2.status, "has_reasoning": step2.has_reasoning, "error": step2.error}

        if step2.status == 200 and not step2.has_reasoning:
            thinking_off_param = "thinking_object"
        else:
            # ─── Step 3: 尝试用 enable_thinking 布尔格式关闭 ───
            step3 = await _probe(url, headers, data.model_name, {"enable_thinking": False})
            details["step3"] = {"desc": "enable_thinking布尔格式关闭", "status": step3.status, "has_reasoning": step3.has_reasoning, "error": step3.error}

            if step3.status == 200 and not step3.has_reasoning:
                thinking_off_param = "enable_thinking_bool"
            else:
                # ─── Step 4: 尝试用 chat_template_kwargs 格式关闭 ───
                step4 = await _probe(url, headers, data.model_name, {"chat_template_kwargs": {"enable_thinking": False}})
                details["step4"] = {"desc": "chat_template_kwargs格式关闭", "status": step4.status, "has_reasoning": step4.has_reasoning, "error": step4.error}

                if step4.status == 200 and not step4.has_reasoning:
                    thinking_off_param = "chat_template_kwargs"
                else:
                    # ─── Step 5: 尝试用 reasoning 对象格式关闭 ───
                    step5 = await _probe(url, headers, data.model_name, {"reasoning": {"enabled": False}})
                    details["step5"] = {"desc": "reasoning对象格式关闭", "status": step5.status, "has_reasoning": step5.has_reasoning, "error": step5.error}

                    if step5.status == 200 and not step5.has_reasoning:
                        thinking_off_param = "reasoning_object"
                    else:
                        # 四种都不行（报错或无效）
                        thinking_off_param = "none"

        # 如果默认 ON，则 thinking_on_param = none（已经默认开启，无需参数）
        thinking_on_param = "none"

    else:
        # thinking_default == "off"，尝试开启
        thinking_off_param = "none"  # 已经默认关闭，无需参数

        # ─── Step 2: 尝试用 thinking 对象格式开启 ───
        step2 = await _probe(url, headers, data.model_name, {"thinking": {"type": "enabled"}})
        details["step2"] = {"desc": "thinking对象格式开启", "status": step2.status, "has_reasoning": step2.has_reasoning, "error": step2.error}

        if step2.status == 200 and step2.has_reasoning:
            thinking_on_param = "thinking_object"
        else:
            # ─── Step 3: 尝试用 enable_thinking 布尔格式开启 ───
            step3 = await _probe(url, headers, data.model_name, {"enable_thinking": True})
            details["step3"] = {"desc": "enable_thinking布尔格式开启", "status": step3.status, "has_reasoning": step3.has_reasoning, "error": step3.error}

            if step3.status == 200 and step3.has_reasoning:
                thinking_on_param = "enable_thinking_bool"
            else:
                # ─── Step 4: 尝试用 chat_template_kwargs 格式开启 ───
                step4 = await _probe(url, headers, data.model_name, {"chat_template_kwargs": {"enable_thinking": True}})
                details["step4"] = {"desc": "chat_template_kwargs格式开启", "status": step4.status, "has_reasoning": step4.has_reasoning, "error": step4.error}

                if step4.status == 200 and step4.has_reasoning:
                    thinking_on_param = "chat_template_kwargs"
                else:
                    # ─── Step 5: 尝试用 reasoning 对象格式开启 ───
                    step5 = await _probe(url, headers, data.model_name, {"reasoning": {"enabled": True}})
                    details["step5"] = {"desc": "reasoning对象格式开启", "status": step5.status, "has_reasoning": step5.has_reasoning, "error": step5.error}

                    if step5.status == 200 and step5.has_reasoning:
                        thinking_on_param = "reasoning_object"
                    else:
                        thinking_on_param = "none"

    return DetectThinkingResponse(
        thinking_default=thinking_default,
        thinking_off_param=thinking_off_param,
        thinking_on_param=thinking_on_param,
        details=details,
    )
