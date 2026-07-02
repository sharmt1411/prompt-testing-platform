"""
模型配置数据模型
"""
from pydantic import BaseModel
from typing import Optional


class ModelConfigCreate(BaseModel):
    name: str
    api_key_id: str
    api_format: str = "openai_chat"  # openai_chat / openai_response / gemini / anthropic
    model_name: str
    temperature: float = 1.0
    top_p: float = 1.0
    thinking: bool = False


class ModelConfigUpdate(BaseModel):
    name: Optional[str] = None
    api_key_id: Optional[str] = None
    api_format: Optional[str] = None
    model_name: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    thinking: Optional[bool] = None


class ModelConfigResponse(BaseModel):
    id: str
    name: str
    api_key_id: str
    api_format: str
    model_name: str
    temperature: float
    top_p: float
    thinking: bool
    created_at: str
    updated_at: str
