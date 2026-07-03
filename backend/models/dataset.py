"""
数据集数据模型
"""
from pydantic import BaseModel
from typing import Optional, List, Dict


class DatasetItemData(BaseModel):
    messages: List[Dict[str, str]]  # [{"role": "user", "content": "..."}]
    expected_answer: str = ""
    variables: Dict[str, str] = {}


class DatasetCreate(BaseModel):
    name: str
    description: str = ""
    items: List[DatasetItemData] = []


class DatasetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class DatasetItemCreate(BaseModel):
    name: str = ""
    description: str = ""
    messages: List[Dict[str, str]]
    expected_answer: str = ""
    variables: Dict[str, str] = {}


class DatasetItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    messages: Optional[List[Dict[str, str]]] = None
    expected_answer: Optional[str] = None
    variables: Optional[Dict[str, str]] = None


class DatasetItemResponse(BaseModel):
    id: str
    dataset_id: str
    name: str = ""
    description: str = ""
    messages: List[Dict[str, str]]
    expected_answer: str
    variables: Dict[str, str]
    order_index: int
    created_at: str


class DatasetResponse(BaseModel):
    id: str
    name: str
    description: str
    item_count: int = 0
    created_at: str
    updated_at: str


class DatasetDetailResponse(BaseModel):
    id: str
    name: str
    description: str
    items: List[DatasetItemResponse] = []
    created_at: str
    updated_at: str
