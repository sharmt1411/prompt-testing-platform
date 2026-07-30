"""
API Key 数据模型
"""
from pydantic import BaseModel
from typing import Optional


class ApiKeyCreate(BaseModel):
    name: str
    provider: str  # openai / gemini / anthropic / custom
    key: str
    base_url: Optional[str] = None
    is_shared: Optional[int] = 0

class ApiKeyUpdate(BaseModel):
    name: Optional[str] = None
    provider: Optional[str] = None
    key: Optional[str] = None
    base_url: Optional[str] = None
    is_shared: Optional[int] = None

class ApiKeyResponse(BaseModel):
    id: str
    user_id: str
    is_shared: int
    name: str
    provider: str
    masked_key: str
    base_url: Optional[str] = None
    created_at: str
    updated_at: str
