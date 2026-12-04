"""
模型配置管理路由
"""
import json
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
import aiosqlite

from backend.database import get_db
from backend.models.model_config import ModelConfigCreate, ModelConfigUpdate, ModelConfigResponse
from backend.utils.auth import get_current_user

router = APIRouter(prefix="/api/models", tags=["Models"])


def _parse_extra_params(raw) -> dict:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


@router.get("", response_model=list[ModelConfigResponse])
async def list_models(db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取所有模型配置"""
    cursor = await db.execute(
        "SELECT * FROM models WHERE user_id = ? OR is_shared = 1 ORDER BY created_at DESC",
        (current_user["id"],)
    )
    rows = await cursor.fetchall()
    return [
        ModelConfigResponse(
            id=row["id"],
            user_id=row["user_id"],
            is_shared=row["is_shared"],
            name=row["name"],
            api_key_id=row["api_key_id"],
            api_format=row["api_format"],
            model_name=row["model_name"],
            temperature=row["temperature"],
            top_p=row["top_p"],
            thinking=bool(row["thinking"]),
            thinking_default=row["thinking_default"] or "unknown",
            thinking_off_param=row["thinking_off_param"] or "unknown",
            thinking_on_param=row["thinking_on_param"] or "unknown",
            extra_params=_parse_extra_params(row["extra_params"] if "extra_params" in row.keys() else None),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        for row in rows
    ]


@router.post("", response_model=ModelConfigResponse)
async def create_model(data: ModelConfigCreate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """添加模型配置"""
    # 验证 API Key 存在且有权限
    cursor = await db.execute("SELECT id FROM api_keys WHERE id = ? AND (user_id = ? OR is_shared = 1)", (data.api_key_id, current_user["id"]))
    if not await cursor.fetchone():
        raise HTTPException(status_code=400, detail="指定的 API Key 不存在或无权限使用")

    model_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    is_shared = data.is_shared if current_user.get("role") == "admin" else 0
    extra_params = data.extra_params if isinstance(data.extra_params, dict) else {}

    await db.execute(
        """INSERT INTO models
           (id, user_id, is_shared, name, api_key_id, api_format, model_name, temperature, top_p, thinking,
            thinking_default, thinking_off_param, thinking_on_param, extra_params, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (model_id, current_user["id"], is_shared, data.name, data.api_key_id, data.api_format, data.model_name,
         data.temperature, data.top_p, int(data.thinking),
         data.thinking_default, data.thinking_off_param, data.thinking_on_param,
         json.dumps(extra_params, ensure_ascii=False),
         now, now),
    )
    await db.commit()

    return ModelConfigResponse(
        id=model_id,
        user_id=current_user["id"],
        is_shared=is_shared,
        name=data.name,
        api_key_id=data.api_key_id,
        api_format=data.api_format,
        model_name=data.model_name,
        temperature=data.temperature,
        top_p=data.top_p,
        thinking=data.thinking,
        thinking_default=data.thinking_default,
        thinking_off_param=data.thinking_off_param,
        thinking_on_param=data.thinking_on_param,
        extra_params=extra_params,
        created_at=now,
        updated_at=now,
    )


@router.put("/{model_id}", response_model=ModelConfigResponse)
async def update_model(model_id: str, data: ModelConfigUpdate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """更新模型配置"""
    cursor = await db.execute("SELECT * FROM models WHERE id = ?", (model_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="模型配置不存在")
        
    if row["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="没有权限修改此模型")

    now = datetime.now(timezone.utc).isoformat()
    name = data.name if data.name is not None else row["name"]
    api_key_id = data.api_key_id if data.api_key_id is not None else row["api_key_id"]
    api_format = data.api_format if data.api_format is not None else row["api_format"]
    model_name = data.model_name if data.model_name is not None else row["model_name"]
    temperature = data.temperature if data.temperature is not None else row["temperature"]
    top_p = data.top_p if data.top_p is not None else row["top_p"]
    thinking = data.thinking if data.thinking is not None else bool(row["thinking"])
    thinking_default = data.thinking_default if data.thinking_default is not None else (row["thinking_default"] or "unknown")
    thinking_off_param = data.thinking_off_param if data.thinking_off_param is not None else (row["thinking_off_param"] or "unknown")
    thinking_on_param = data.thinking_on_param if data.thinking_on_param is not None else (row["thinking_on_param"] or "unknown")
    existing_extra = _parse_extra_params(row["extra_params"] if "extra_params" in row.keys() else None)
    extra_params = data.extra_params if data.extra_params is not None else existing_extra
    
    is_shared = row["is_shared"]
    if data.is_shared is not None and current_user.get("role") == "admin":
        is_shared = data.is_shared

    await db.execute(
        """UPDATE models
           SET name=?, api_key_id=?, api_format=?, model_name=?, temperature=?, top_p=?, thinking=?,
               thinking_default=?, thinking_off_param=?, thinking_on_param=?, extra_params=?, is_shared=?, updated_at=?
           WHERE id=?""",
        (name, api_key_id, api_format, model_name, temperature, top_p, int(thinking),
         thinking_default, thinking_off_param, thinking_on_param,
         json.dumps(extra_params, ensure_ascii=False),
         is_shared, now, model_id),
    )
    await db.commit()

    return ModelConfigResponse(
        id=model_id,
        user_id=row["user_id"],
        is_shared=is_shared,
        name=name,
        api_key_id=api_key_id,
        api_format=api_format,
        model_name=model_name,
        temperature=temperature,
        top_p=top_p,
        thinking=thinking,
        thinking_default=thinking_default,
        thinking_off_param=thinking_off_param,
        thinking_on_param=thinking_on_param,
        extra_params=extra_params,
        created_at=row["created_at"],
        updated_at=now,
    )


@router.delete("/{model_id}")
async def delete_model(model_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """删除模型配置"""
    cursor = await db.execute("SELECT id, user_id FROM models WHERE id = ?", (model_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="模型配置不存在")
        
    if row["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="没有权限删除此模型")

    await db.execute("DELETE FROM models WHERE id = ?", (model_id,))
    await db.commit()
    return {"message": "删除成功"}


