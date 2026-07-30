from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import aiosqlite
from backend.database import get_db
from backend.utils.auth import verify_password, create_access_token, get_password_hash, get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])

class LoginRequest(BaseModel):
    username: str
    password: str

@router.post("/login")
async def login(request: LoginRequest, db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute("SELECT id, username, password_hash, role FROM users WHERE username = ?", (request.username,)) as cursor:
        user = await cursor.fetchone()
        
    if not user or not verify_password(request.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    access_token = create_access_token(data={
        "sub": user["id"],
        "username": user["username"],
        "role": user["role"]
    })
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"]
        }
    }

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

@router.put("/password")
async def change_password(request: ChangePasswordRequest, current_user: dict = Depends(get_current_user), db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute("SELECT password_hash FROM users WHERE id = ?", (current_user["id"],)) as cursor:
        user = await cursor.fetchone()
        
    if not user or not verify_password(request.old_password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="旧密码错误"
        )
        
    new_hash = get_password_hash(request.new_password)
    await db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, current_user["id"]))
    await db.commit()
    
    return {"status": "ok", "message": "密码修改成功"}
