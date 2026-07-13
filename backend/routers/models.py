"""
模型配置管理路由
"""
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
import aiosqlite

from backend.database import get_db
from backend.models.model_config import ModelConfigCreate, ModelConfigUpdate, ModelConfigResponse

router = APIRouter(prefix="/api/models", tags=["Models"])


@router.get("", response_model=list[ModelConfigResponse])
async def list_models(db: aiosqlite.Connection = Depends(get_db)):
    """获取所有模型配置"""
    cursor = await db.execute("SELECT * FROM models ORDER BY created_at DESC")
    rows = await cursor.fetchall()
    return [
        ModelConfigResponse(
            id=row["id"],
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
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        for row in rows
    ]


@router.post("", response_model=ModelConfigResponse)
async def create_model(data: ModelConfigCreate, db: aiosqlite.Connection = Depends(get_db)):
    """添加模型配置"""
    # 验证 API Key 存在
    cursor = await db.execute("SELECT id FROM api_keys WHERE id = ?", (data.api_key_id,))
    if not await cursor.fetchone():
        raise HTTPException(status_code=400, detail="指定的 API Key 不存在")

    model_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    await db.execute(
        """INSERT INTO models
           (id, name, api_key_id, api_format, model_name, temperature, top_p, thinking,
            thinking_default, thinking_off_param, thinking_on_param, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (model_id, data.name, data.api_key_id, data.api_format, data.model_name,
         data.temperature, data.top_p, int(data.thinking),
         data.thinking_default, data.thinking_off_param, data.thinking_on_param,
         now, now),
    )
    await db.commit()

    return ModelConfigResponse(
        id=model_id,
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
        created_at=now,
        updated_at=now,
    )


@router.put("/{model_id}", response_model=ModelConfigResponse)
async def update_model(model_id: str, data: ModelConfigUpdate, db: aiosqlite.Connection = Depends(get_db)):
    """更新模型配置"""
    cursor = await db.execute("SELECT * FROM models WHERE id = ?", (model_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="模型配置不存在")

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

    await db.execute(
        """UPDATE models
           SET name=?, api_key_id=?, api_format=?, model_name=?, temperature=?, top_p=?, thinking=?,
               thinking_default=?, thinking_off_param=?, thinking_on_param=?, updated_at=?
           WHERE id=?""",
        (name, api_key_id, api_format, model_name, temperature, top_p, int(thinking),
         thinking_default, thinking_off_param, thinking_on_param, now, model_id),
    )
    await db.commit()

    return ModelConfigResponse(
        id=model_id,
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
        created_at=row["created_at"],
        updated_at=now,
    )


@router.delete("/{model_id}")
async def delete_model(model_id: str, db: aiosqlite.Connection = Depends(get_db)):
    """删除模型配置"""
    cursor = await db.execute("SELECT id FROM models WHERE id = ?", (model_id,))
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="模型配置不存在")

    await db.execute("DELETE FROM models WHERE id = ?", (model_id,))
    await db.commit()
    return {"message": "删除成功"}


