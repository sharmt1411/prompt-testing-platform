"""
对话测试路由
"""
import json
import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
import aiosqlite

from backend.database import get_db
from backend.utils.auth import get_current_user
from backend.models.conversation import (
    ChatSendRequest, RegenerateRequest, ConversationCreate,
    MessageUpdate, MessageResponse, ConversationResponse,
    ConversationListItem, MessageData,
)
from backend.utils.crypto import decrypt_key
from backend.services.llm.base import ChatMessage, deep_merge_dict
from backend.services.llm.openai_chat import OpenAIChatAdapter
from backend.services.llm.gemini import GeminiAdapter, GeminiLegacyAdapter
from backend.services.llm.anthropic import AnthropicAdapter

router = APIRouter(prefix="/api", tags=["Chat"])


async def get_llm_adapter(
    model_id: str, 
    db: aiosqlite.Connection,
    current_user_id: str,
    override_temp: float = None,
    override_top_p: float = None,
    override_thinking: bool = None,
    override_extra_params: dict = None,
):
    """根据模型 ID 创建对应的 LLM 适配器"""
    cursor = await db.execute("SELECT * FROM models WHERE id = ? AND (user_id = ? OR is_shared = 1)", (model_id, current_user_id))
    model = await cursor.fetchone()
    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在或无权限")

    cursor = await db.execute("SELECT * FROM api_keys WHERE id = ?", (model["api_key_id"],))
    api_key_row = await cursor.fetchone()
    if not api_key_row:
        raise HTTPException(status_code=404, detail="关联的 API Key 不存在")

    api_key = decrypt_key(api_key_row["encrypted_key"])
    base_url = api_key_row["base_url"]
    api_format = model["api_format"]

    # 合并模型级持久化 extra_params 与测试期临时 override_extra_params
    merged_extra_params = {}
    if "extra_params" in model.keys() and model["extra_params"]:
        try:
            parsed = json.loads(model["extra_params"])
            if isinstance(parsed, dict):
                merged_extra_params = parsed
        except Exception:
            pass
    if isinstance(override_extra_params, dict) and override_extra_params:
        deep_merge_dict(merged_extra_params, override_extra_params)

    adapter_kwargs = {
        "api_key": api_key,
        "model_name": model["model_name"],
        "base_url": base_url,
        "temperature": override_temp if override_temp is not None else model["temperature"],
        "top_p": override_top_p if override_top_p is not None else model["top_p"],
        "thinking": override_thinking if override_thinking is not None else bool(model["thinking"]),
        "thinking_off_param": model["thinking_off_param"] or "unknown",
        "thinking_on_param": model["thinking_on_param"] or "unknown",
        "extra_params": merged_extra_params,
    }

    if api_format == "openai_chat":
        return OpenAIChatAdapter(**adapter_kwargs)
    # 后续阶段支持更多格式
    # elif api_format == "openai_response":
    #     return OpenAIResponseAdapter(**adapter_kwargs)
    elif api_format in ("gemini", "gemini_interactions"):
        return GeminiAdapter(**adapter_kwargs)
    elif api_format == "gemini_legacy":
        return GeminiLegacyAdapter(**adapter_kwargs)
    elif api_format == "anthropic":
        return AnthropicAdapter(**adapter_kwargs)
    else:
        raise HTTPException(status_code=400, detail=f"暂不支持的 API 格式: {api_format}")


@router.post("/chat/send")
async def chat_send(data: ChatSendRequest, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """
    发送消息并获取流式响应（SSE）
    """
    adapter = await get_llm_adapter(data.model_id, db, current_user["id"], data.temperature, data.top_p, data.thinking, data.extra_params)
    messages = [ChatMessage(role=m.role, content=m.content if m.content is not None else "", reasoning_content=m.reasoning_content, tool_calls=m.tool_calls, tool_call_id=m.tool_call_id, name=m.name) for m in data.messages]

    async def event_stream():
        try:
            async for chunk in adapter.chat_stream(messages, tools=data.tools):
                if chunk.startswith("[STATS]"):
                    # 发送统计信息事件
                    stats_json = chunk[7:]
                    yield f"event: stats\ndata: {stats_json}\n\n"
                elif chunk.startswith("[REASONING]"):
                    reasoning = chunk[11:]
                    yield f"data: {json.dumps({'reasoning_content': reasoning})}\n\n"
                elif chunk.startswith("[TOOL_CALL_CHUNK]"):
                    tool_calls_json = chunk[17:]
                    yield f"event: tool_calls\ndata: {tool_calls_json}\n\n"
                else:
                    # 发送内容 token
                    yield f"data: {json.dumps({'content': chunk})}\n\n"
            yield "event: done\ndata: {}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat/regenerate")
async def chat_regenerate(data: RegenerateRequest, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """从指定节点重新生成（流式 SSE）"""
    adapter = await get_llm_adapter(data.model_id, db, current_user["id"], data.temperature, data.top_p, data.thinking, data.extra_params)
    messages = [ChatMessage(role=m.role, content=m.content if m.content is not None else "", reasoning_content=m.reasoning_content, tool_calls=m.tool_calls, tool_call_id=m.tool_call_id, name=m.name) for m in data.messages]

    async def event_stream():
        try:
            async for chunk in adapter.chat_stream(messages, tools=data.tools):
                if chunk.startswith("[STATS]"):
                    stats_json = chunk[7:]
                    yield f"event: stats\ndata: {stats_json}\n\n"
                elif chunk.startswith("[REASONING]"):
                    reasoning = chunk[11:]
                    yield f"data: {json.dumps({'reasoning_content': reasoning})}\n\n"
                elif chunk.startswith("[TOOL_CALL_CHUNK]"):
                    tool_calls_json = chunk[17:]
                    yield f"event: tool_calls\ndata: {tool_calls_json}\n\n"
                else:
                    yield f"data: {json.dumps({'content': chunk})}\n\n"
            yield "event: done\ndata: {}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ========== 对话历史管理 ==========

@router.get("/conversations", response_model=list[ConversationListItem])
async def list_conversations(db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取对话历史列表"""
    cursor = await db.execute("""
        SELECT c.*, COUNT(m.id) as message_count
        FROM conversations c
        LEFT JOIN messages m ON m.conversation_id = c.id
        WHERE c.user_id = ?
        GROUP BY c.id
        ORDER BY c.updated_at DESC
    """, (current_user["id"],))
    rows = await cursor.fetchall()
    return [
        ConversationListItem(
            id=row["id"],
            name=row["name"],
            model_id=row["model_id"],
            message_count=row["message_count"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        for row in rows
    ]


@router.get("/conversations/{conv_id}", response_model=ConversationResponse)
async def get_conversation(conv_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取单个对话详情"""
    cursor = await db.execute("SELECT * FROM conversations WHERE id = ? AND user_id = ?", (conv_id, current_user["id"]))
    conv = await cursor.fetchone()
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在或无权限")

    cursor = await db.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY order_index",
        (conv_id,),
    )
    msgs = await cursor.fetchall()

    return ConversationResponse(
        id=conv["id"],
        name=conv["name"],
        model_id=conv["model_id"],
        system_prompt=conv["system_prompt"] if "system_prompt" in conv.keys() else "",
        tools=conv["tools"] if "tools" in conv.keys() else "",
        messages=[
            MessageResponse(
                id=m["id"],
                role=m["role"],
                content=m["content"],
                reasoning_content=m["reasoning_content"] if "reasoning_content" in m.keys() else None,
                tool_calls=json.loads(m["tool_calls"]) if "tool_calls" in m.keys() and m["tool_calls"] else None,
                tool_call_id=m["tool_call_id"] if "tool_call_id" in m.keys() else None,
                name=m["name"] if "name" in m.keys() else None,
                order_index=m["order_index"],
                stats=json.loads(m["stats"]) if m["stats"] else None,
                created_at=m["created_at"],
            )
            for m in msgs
        ],
        created_at=conv["created_at"],
        updated_at=conv["updated_at"],
    )


@router.post("/conversations", response_model=ConversationResponse)
async def save_conversation(data: ConversationCreate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """保存对话"""
    conv_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    await db.execute(
        "INSERT INTO conversations (id, user_id, name, model_id, system_prompt, tools, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (conv_id, current_user["id"], data.name, data.model_id, data.system_prompt, data.tools, now, now),
    )

    msg_responses = []
    for i, msg in enumerate(data.messages):
        msg_id = str(uuid.uuid4())
        await db.execute(
            "INSERT INTO messages (id, conversation_id, role, content, reasoning_content, tool_calls, tool_call_id, name, order_index, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (msg_id, conv_id, msg.role, msg.content, msg.reasoning_content, json.dumps(msg.tool_calls) if msg.tool_calls else None, msg.tool_call_id, msg.name, i, now),
        )
        msg_responses.append(MessageResponse(
            id=msg_id, role=msg.role, content=msg.content, reasoning_content=msg.reasoning_content,
            tool_calls=msg.tool_calls, tool_call_id=msg.tool_call_id, name=msg.name,
            order_index=i, created_at=now,
        ))

    await db.commit()

    return ConversationResponse(
        id=conv_id, name=data.name, model_id=data.model_id,
        system_prompt=data.system_prompt, tools=data.tools,
        messages=msg_responses, created_at=now, updated_at=now,
    )


@router.delete("/conversations/{conv_id}")
async def delete_conversation(conv_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """删除对话"""
    await db.execute("DELETE FROM conversations WHERE id = ? AND user_id = ?", (conv_id, current_user["id"]))
    await db.commit()
    return {"message": "删除成功"}


@router.put("/conversations/{conv_id}/messages/{msg_id}", response_model=MessageResponse)
async def update_message(conv_id: str, msg_id: str, data: MessageUpdate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """编辑消息内容"""
    # 验证对话归属
    c = await db.execute("SELECT id FROM conversations WHERE id = ? AND user_id = ?", (conv_id, current_user["id"]))
    if not await c.fetchone():
        raise HTTPException(status_code=403, detail="无权限操作此对话")

    cursor = await db.execute(
        "SELECT * FROM messages WHERE id = ? AND conversation_id = ?",
        (msg_id, conv_id),
    )
    msg = await cursor.fetchone()
    if not msg:
        raise HTTPException(status_code=404, detail="消息不存在")

    now = datetime.now(timezone.utc).isoformat()
    await db.execute(
        "UPDATE messages SET content = ?, reasoning_content = ?, tool_calls = ?, tool_call_id = ?, name = ? WHERE id = ?",
        (data.content, data.reasoning_content, json.dumps(data.tool_calls) if data.tool_calls else None, data.tool_call_id, data.name, msg_id),
    )
    await db.execute(
        "UPDATE conversations SET updated_at = ? WHERE id = ?",
        (now, conv_id),
    )
    await db.commit()

    return MessageResponse(
        id=msg_id,
        role=msg["role"],
        content=data.content,
        reasoning_content=data.reasoning_content,
        tool_calls=data.tool_calls,
        tool_call_id=data.tool_call_id,
        name=data.name,
        order_index=msg["order_index"],
        stats=json.loads(msg["stats"]) if msg["stats"] else None,
        created_at=msg["created_at"],
    )


@router.delete("/conversations/{conv_id}/messages/{msg_id}")
async def delete_message(conv_id: str, msg_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """删除对话中的某条消息"""
    c = await db.execute("SELECT id FROM conversations WHERE id = ? AND user_id = ?", (conv_id, current_user["id"]))
    if not await c.fetchone():
        raise HTTPException(status_code=403, detail="无权限操作此对话")

    await db.execute("DELETE FROM messages WHERE id = ? AND conversation_id = ?", (msg_id, conv_id))
    now = datetime.now(timezone.utc).isoformat()
    await db.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conv_id))
    await db.commit()
    return {"message": "消息删除成功"}
