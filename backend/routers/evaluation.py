import uuid
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
import aiosqlite

from config import DB_PATH
from backend.database import get_db
from backend.models.evaluation import EvalTaskCreate, EvalTaskResponse, EvalTaskListItem, EvalResultItem
from backend.services.evaluation import run_eval_task
from backend.utils.auth import get_current_user

router = APIRouter(prefix="/api/eval", tags=["Evaluation"])

def get_utc_now():
    return datetime.now(timezone.utc).isoformat()

@router.post("/start", response_model=EvalTaskResponse)
async def start_eval_task(
    data: EvalTaskCreate, 
    background_tasks: BackgroundTasks,
    db: aiosqlite.Connection = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """创建并启动一个后台评测任务"""
    task_id = str(uuid.uuid4())
    now = get_utc_now()
    
    # 验证数据集是否存在且有权限
    cursor = await db.execute("SELECT id FROM datasets WHERE id = ? AND user_id = ?", (data.dataset_id, current_user["id"]))
    if not await cursor.fetchone():
        raise HTTPException(status_code=400, detail="指定的数据集不存在或无权限")
        
    # 验证模型是否存在且有权限
    for model_id in data.model_ids:
        cursor = await db.execute("SELECT id FROM models WHERE id = ? AND (user_id = ? OR is_shared = 1)", (model_id, current_user["id"]))
        if not await cursor.fetchone():
            raise HTTPException(status_code=400, detail=f"指定的模型 {model_id} 不存在或无权限")
            
    if data.match_type in ["llm", "hybrid"]:
        if not data.llm_judge_model_id:
            raise HTTPException(status_code=400, detail="当前匹配模式需要提供 LLM 评委模型ID")
        cursor = await db.execute("SELECT id FROM models WHERE id = ? AND (user_id = ? OR is_shared = 1)", (data.llm_judge_model_id, current_user["id"]))
        if not await cursor.fetchone():
            raise HTTPException(status_code=400, detail=f"指定的评委模型 {data.llm_judge_model_id} 不存在或无权限")
    
    await db.execute(
        """INSERT INTO eval_tasks 
           (id, user_id, name, dataset_id, model_ids, eval_mode, match_type, threshold, llm_judge_model_id, temperature, top_p, thinking, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (task_id, current_user["id"], data.name, data.dataset_id, json.dumps(data.model_ids), 
         data.eval_mode, data.match_type, data.threshold, data.llm_judge_model_id, 
         data.temperature, data.top_p, 1 if data.thinking else 0,
         "running", now, now)
    )
    await db.commit()
    
    # 将实际的评测任务发送到后台执行
    background_tasks.add_task(run_eval_task, task_id, DB_PATH)
    
    return EvalTaskResponse(
        id=task_id,
        name=data.name,
        dataset_id=data.dataset_id,
        model_ids=data.model_ids,
        eval_mode=data.eval_mode,
        match_type=data.match_type,
        threshold=data.threshold or 0.9,
        llm_judge_model_id=data.llm_judge_model_id,
        temperature=data.temperature,
        top_p=data.top_p,
        thinking=data.thinking,
        status="running",
        results=None,
        created_at=now,
        updated_at=now
    )

@router.get("/tasks", response_model=list[EvalTaskListItem])
async def list_eval_tasks(db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取评测任务列表"""
    cursor = await db.execute("SELECT * FROM eval_tasks WHERE user_id = ? ORDER BY created_at DESC", (current_user["id"],))
    rows = await cursor.fetchall()
    
    res = []
    for row in rows:
        model_ids = json.loads(row["model_ids"])
        res.append({
            "id": row["id"],
            "name": row["name"],
            "dataset_id": row["dataset_id"],
            "eval_mode": row["eval_mode"],
            "match_type": row["match_type"],
            "status": row["status"],
            "model_count": len(model_ids),
            "created_at": row["created_at"]
        })
    return res

@router.get("/tasks/{task_id}", response_model=EvalTaskResponse)
async def get_eval_task(task_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取单个评测任务的详情（包含结果）"""
    cursor = await db.execute("SELECT * FROM eval_tasks WHERE id = ? AND user_id = ?", (task_id, current_user["id"]))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="评测任务不存在或无权限")
        
    results_data = []
    if row["results"]:
        results_raw = json.loads(row["results"])
        for r in results_raw:
            results_data.append(EvalResultItem(**r))
            
    return EvalTaskResponse(
        id=row["id"],
        name=row["name"],
        dataset_id=row["dataset_id"],
        model_ids=json.loads(row["model_ids"]),
        eval_mode=row["eval_mode"],
        match_type=row["match_type"],
        threshold=row["threshold"],
        llm_judge_model_id=row["llm_judge_model_id"],
        status=row["status"],
        results=results_data if results_data else None,
        created_at=row["created_at"],
        updated_at=row["updated_at"]
    )

@router.delete("/tasks/{task_id}")
async def delete_eval_task(task_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """删除评测任务"""
    await db.execute("DELETE FROM eval_tasks WHERE id = ? AND user_id = ?", (task_id, current_user["id"]))
    await db.commit()
    return {"status": "ok"}
