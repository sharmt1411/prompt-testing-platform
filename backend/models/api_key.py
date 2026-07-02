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


class ApiKeyUpdate(BaseModel):
    name: Optional[str] = None
    provider: Optional[str] = None
    key: Optional[str] = None
    base_url: Optional[str] = None


class ApiKeyResponse(BaseModel):
    id: str
    name: str
    provider: str
    masked_key: str
    base_url: Optional[str] = None
    created_at: str
    updated_at: str
