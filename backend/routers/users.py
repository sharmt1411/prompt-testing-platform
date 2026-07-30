from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import aiosqlite
import uuid
from datetime import datetime, timezone
from backend.database import get_db
from backend.utils.auth import get_current_admin, get_password_hash

router = APIRouter(prefix="/api/users", tags=["users"])

class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "user"

@router.get("")
async def get_users(db: aiosqlite.Connection = Depends(get_db), current_admin: dict = Depends(get_current_admin)):
    async with db.execute("SELECT id, username, role, created_at FROM users") as cursor:
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

@router.post("")
async def create_user(user: UserCreate, db: aiosqlite.Connection = Depends(get_db), current_admin: dict = Depends(get_current_admin)):
    async with db.execute("SELECT id FROM users WHERE username = ?", (user.username,)) as cursor:
        if await cursor.fetchone():
            raise HTTPException(status_code=400, detail="Username already registered")
            
    user_id = str(uuid.uuid4())
    hashed_pw = get_password_hash(user.password)
    now_str = datetime.now(timezone.utc).isoformat()
    
    await db.execute(
        "INSERT INTO users (id, username, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, user.username, hashed_pw, user.role, now_str)
    )
    await db.commit()
    return {"id": user_id, "username": user.username, "role": user.role}

@router.delete("/{user_id}")
async def delete_user(user_id: str, db: aiosqlite.Connection = Depends(get_db), current_admin: dict = Depends(get_current_admin)):
    if user_id == current_admin["id"]:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
        
    await db.execute("DELETE FROM api_keys WHERE user_id = ?", (user_id,))
    await db.execute("DELETE FROM models WHERE user_id = ?", (user_id,))
    await db.execute("DELETE FROM conversations WHERE user_id = ?", (user_id,))
    await db.execute("DELETE FROM datasets WHERE user_id = ?", (user_id,))
    await db.execute("DELETE FROM eval_tasks WHERE user_id = ?", (user_id,))
    
    await db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    await db.commit()
    return {"status": "success"}
