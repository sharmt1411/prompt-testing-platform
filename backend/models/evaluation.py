"""
评测数据模型
"""
from pydantic import BaseModel
from typing import Optional, List


class EvalTaskCreate(BaseModel):
    name: str
    dataset_id: str
    model_ids: List[str]
    eval_mode: str = "last_only"  # last_only / all_rounds
    match_type: str = "exact"  # exact / similarity / llm / hybrid
    threshold: float = 0.9
    llm_judge_model_id: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    thinking: Optional[bool] = None


class EvalResultItem(BaseModel):
    item_id: str
    model_id: str
    model_name: str
    output: str
    expected: str
    match_type: str
    score: float
    passed: bool
    reason: str = ""
    stats: Optional[dict] = None
    prompt_msgs: Optional[List[dict]] = None


class EvalTaskResponse(BaseModel):
    id: str
    name: str
    dataset_id: str
    model_ids: List[str]
    eval_mode: str
    match_type: str
    threshold: float
    llm_judge_model_id: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    thinking: Optional[bool] = None
    status: str
    results: Optional[List[EvalResultItem]] = None
    created_at: str
    updated_at: str


class EvalTaskListItem(BaseModel):
    id: str
    name: str
    dataset_id: str
    eval_mode: str
    match_type: str
    status: str
    model_count: int = 0
    created_at: str
