"""
模型配置数据模型
"""
from pydantic import BaseModel
from typing import Optional, Dict, Any


class ModelConfigCreate(BaseModel):
    name: str
    api_key_id: str
    api_format: str = "openai_chat"  # openai_chat / openai_response / gemini / anthropic
    model_name: str
    temperature: float = 1.0
    top_p: float = 1.0
    thinking: bool = False
    thinking_default: str = "unknown"    # unknown / on / off
    thinking_off_param: str = "unknown"  # unknown / none / thinking_object / enable_thinking_bool / chat_template_kwargs / reasoning_object
    thinking_on_param: str = "unknown"   # unknown / none / thinking_object / enable_thinking_bool / chat_template_kwargs / reasoning_object / low / medium / high / xhigh
    extra_params: Optional[Dict[str, Any]] = None
    is_shared: Optional[int] = 0

class ModelConfigUpdate(BaseModel):
    name: Optional[str] = None
    api_key_id: Optional[str] = None
    api_format: Optional[str] = None
    model_name: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    thinking: Optional[bool] = None
    thinking_default: Optional[str] = None
    thinking_off_param: Optional[str] = None
    thinking_on_param: Optional[str] = None
    extra_params: Optional[Dict[str, Any]] = None
    is_shared: Optional[int] = None

class ModelConfigResponse(BaseModel):
    id: str
    user_id: str
    is_shared: int
    name: str
    api_key_id: str
    api_format: str
    model_name: str
    temperature: float
    top_p: float
    thinking: bool
    thinking_default: str
    thinking_off_param: str
    thinking_on_param: str
    extra_params: Dict[str, Any] = {}
    created_at: str
    updated_at: str
