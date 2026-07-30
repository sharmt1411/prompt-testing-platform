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
from backend.utils.auth import get_current_user

router = APIRouter(prefix="/api/keys", tags=["API Keys"])


@router.get("", response_model=list[ApiKeyResponse])
async def list_keys(db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取所有 API Key（脱敏显示）"""
    cursor = await db.execute(
        "SELECT * FROM api_keys WHERE user_id = ? OR is_shared = 1 ORDER BY created_at DESC",
        (current_user["id"],)
    )
    rows = await cursor.fetchall()
    result = []
    for row in rows:
        plain_key = decrypt_key(row["encrypted_key"])
        result.append(ApiKeyResponse(
            id=row["id"],
            user_id=row["user_id"],
            is_shared=row["is_shared"],
            name=row["name"],
            provider=row["provider"],
            masked_key=mask_key(plain_key),
            base_url=row["base_url"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        ))
    return result


@router.post("", response_model=ApiKeyResponse)
async def create_key(data: ApiKeyCreate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """添加 API Key"""
    key_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    encrypted = encrypt_key(data.key)
    
    # Only admin can set is_shared to 1
    is_shared = data.is_shared if current_user.get("role") == "admin" else 0

    await db.execute(
        "INSERT INTO api_keys (id, user_id, is_shared, name, provider, encrypted_key, base_url, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (key_id, current_user["id"], is_shared, data.name, data.provider, encrypted, data.base_url, now, now),
    )
    await db.commit()

    return ApiKeyResponse(
        id=key_id,
        user_id=current_user["id"],
        is_shared=is_shared,
        name=data.name,
        provider=data.provider,
        masked_key=mask_key(data.key),
        base_url=data.base_url,
        created_at=now,
        updated_at=now,
    )


@router.put("/{key_id}", response_model=ApiKeyResponse)
async def update_key(key_id: str, data: ApiKeyUpdate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """更新 API Key"""
    cursor = await db.execute("SELECT * FROM api_keys WHERE id = ?", (key_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="API Key 不存在")
        
    if row["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="没有权限修改此 API Key")

    now = datetime.now(timezone.utc).isoformat()
    name = data.name if data.name is not None else row["name"]
    provider = data.provider if data.provider is not None else row["provider"]
    base_url = data.base_url if data.base_url is not None else row["base_url"]
    
    is_shared = row["is_shared"]
    if data.is_shared is not None and current_user.get("role") == "admin":
        is_shared = data.is_shared

    if data.key is not None:
        encrypted = encrypt_key(data.key)
        plain_key = data.key
    else:
        encrypted = row["encrypted_key"]
        plain_key = decrypt_key(encrypted)

    await db.execute(
        "UPDATE api_keys SET name=?, provider=?, encrypted_key=?, base_url=?, is_shared=?, updated_at=? WHERE id=?",
        (name, provider, encrypted, base_url, is_shared, now, key_id),
    )
    await db.commit()

    return ApiKeyResponse(
        id=key_id,
        user_id=row["user_id"],
        is_shared=is_shared,
        name=name,
        provider=provider,
        masked_key=mask_key(plain_key),
        base_url=base_url,
        created_at=row["created_at"],
        updated_at=now,
    )


@router.delete("/{key_id}")
async def delete_key(key_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """删除 API Key"""
    cursor = await db.execute("SELECT id, user_id FROM api_keys WHERE id = ?", (key_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="API Key 不存在")
        
    if row["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="没有权限删除此 API Key")

    await db.execute("DELETE FROM api_keys WHERE id = ?", (key_id,))
    await db.commit()
    return {"message": "删除成功"}
