"""
全局设置路由
"""
from fastapi import APIRouter, Depends
import aiosqlite

from backend.utils.auth import get_current_user, get_current_admin
from backend.database import get_db

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("")
async def get_settings(db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取所有全局设置"""
    cursor = await db.execute("SELECT * FROM settings")
    rows = await cursor.fetchall()
    return {row["key"]: row["value"] for row in rows}


@router.put("")
async def update_settings(data: dict, db: aiosqlite.Connection = Depends(get_db), current_admin: dict = Depends(get_current_admin)):
    """更新全局设置"""
    for key, value in data.items():
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, str(value)),
        )
    await db.commit()
    return {"message": "设置已更新"}
