"""
对话数据模型
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class MessageData(BaseModel):
    role: str  # system / user / assistant / tool
    content: Optional[str] = ""
    reasoning_content: Optional[str] = None
    tool_calls: Optional[list] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None


class ChatSendRequest(BaseModel):
    model_id: str
    messages: List[MessageData]
    conversation_id: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    thinking: Optional[bool] = None
    tools: Optional[list] = None
    extra_params: Optional[Dict[str, Any]] = None


class MessageUpdate(BaseModel):
    content: Optional[str] = ""
    reasoning_content: Optional[str] = None
    tool_calls: Optional[list] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None


class RegenerateRequest(BaseModel):
    model_id: str
    messages: List[MessageData]  # 截取到当前节点的历史消息
    conversation_id: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    thinking: Optional[bool] = None
    tools: Optional[list] = None
    extra_params: Optional[Dict[str, Any]] = None


class ConversationCreate(BaseModel):
    name: str
    model_id: Optional[str] = None
    messages: List[MessageData] = []
    system_prompt: str = ""
    tools: str = ""


class MessageResponse(BaseModel):
    id: str
    role: str
    content: Optional[str] = ""
    reasoning_content: Optional[str] = None
    tool_calls: Optional[list] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None
    order_index: int
    stats: Optional[dict] = None
    created_at: str


class ConversationResponse(BaseModel):
    id: str
    name: str
    model_id: Optional[str] = None
    messages: List[MessageResponse] = []
    system_prompt: str = ""
    tools: str = ""
    created_at: str
    updated_at: str


class ConversationListItem(BaseModel):
    id: str
    name: str
    model_id: Optional[str] = None
    message_count: int = 0
    created_at: str
    updated_at: str
