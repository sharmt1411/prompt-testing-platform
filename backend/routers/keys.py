"""
API Key 管理路由
"""
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
import aiosqlite

from backend.database import get_db
from backend.models.api_key import ApiKeyCreate, ApiKeyUpdate, ApiKeyResponse
from backend.utils.crypto import encrypt_key, decrypt_key, mask_key

router = APIRouter(prefix="/api/keys", tags=["API Keys"])


@router.get("", response_model=list[ApiKeyResponse])
async def list_keys(db: aiosqlite.Connection = Depends(get_db)):
    """获取所有 API Key（脱敏显示）"""
    cursor = await db.execute(
        "SELECT * FROM api_keys ORDER BY created_at DESC"
    )
    rows = await cursor.fetchall()
    result = []
    for row in rows:
        plain_key = decrypt_key(row["encrypted_key"])
        result.append(ApiKeyResponse(
            id=row["id"],
            name=row["name"],
            provider=row["provider"],
            masked_key=mask_key(plain_key),
            base_url=row["base_url"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        ))
    return result


@router.post("", response_model=ApiKeyResponse)
async def create_key(data: ApiKeyCreate, db: aiosqlite.Connection = Depends(get_db)):
    """添加 API Key"""
    key_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    encrypted = encrypt_key(data.key)

    await db.execute(
        "INSERT INTO api_keys (id, name, provider, encrypted_key, base_url, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (key_id, data.name, data.provider, encrypted, data.base_url, now, now),
    )
    await db.commit()

    return ApiKeyResponse(
        id=key_id,
        name=data.name,
        provider=data.provider,
        masked_key=mask_key(data.key),
        base_url=data.base_url,
        created_at=now,
        updated_at=now,
    )


@router.put("/{key_id}", response_model=ApiKeyResponse)
async def update_key(key_id: str, data: ApiKeyUpdate, db: aiosqlite.Connection = Depends(get_db)):
    """更新 API Key"""
    cursor = await db.execute("SELECT * FROM api_keys WHERE id = ?", (key_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="API Key 不存在")

    now = datetime.now(timezone.utc).isoformat()
    name = data.name if data.name is not None else row["name"]
    provider = data.provider if data.provider is not None else row["provider"]
    base_url = data.base_url if data.base_url is not None else row["base_url"]

    if data.key is not None:
        encrypted = encrypt_key(data.key)
        plain_key = data.key
    else:
        encrypted = row["encrypted_key"]
        plain_key = decrypt_key(encrypted)

    await db.execute(
        "UPDATE api_keys SET name=?, provider=?, encrypted_key=?, base_url=?, updated_at=? WHERE id=?",
        (name, provider, encrypted, base_url, now, key_id),
    )
    await db.commit()

    return ApiKeyResponse(
        id=key_id,
        name=name,
        provider=provider,
        masked_key=mask_key(plain_key),
        base_url=base_url,
        created_at=row["created_at"],
        updated_at=now,
    )


@router.delete("/{key_id}")
async def delete_key(key_id: str, db: aiosqlite.Connection = Depends(get_db)):
    """删除 API Key"""
    cursor = await db.execute("SELECT id FROM api_keys WHERE id = ?", (key_id,))
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="API Key 不存在")

    await db.execute("DELETE FROM api_keys WHERE id = ?", (key_id,))
    await db.commit()
    return {"message": "删除成功"}
