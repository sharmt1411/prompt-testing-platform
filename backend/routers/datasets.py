import uuid
from datetime import datetime, timezone
import json
from fastapi import APIRouter, Depends, HTTPException
import aiosqlite

from backend.database import get_db
from backend.utils.auth import get_current_user
from backend.models.dataset import (
    DatasetCreate,
    DatasetUpdate,
    DatasetItemCreate,
    DatasetItemUpdate,
    DatasetResponse,
    DatasetDetailResponse,
    DatasetItemResponse
)

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])

def get_utc_now():
    return datetime.now(timezone.utc).isoformat()

@router.get("", response_model=list[DatasetResponse])
async def list_datasets(db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取所有数据集"""
    cursor = await db.execute("SELECT * FROM datasets WHERE user_id = ? ORDER BY created_at DESC", (current_user["id"],))
    datasets = await cursor.fetchall()
    
    res = []
    for row in datasets:
        # 获取 item_count
        c = await db.execute("SELECT COUNT(*) FROM dataset_items WHERE dataset_id = ?", (row["id"],))
        count_row = await c.fetchone()
        
        res.append({
            "id": row["id"],
            "name": row["name"],
            "description": row["description"],
            "item_count": count_row[0] if count_row else 0,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        })
    return res

@router.post("", response_model=DatasetResponse)
async def create_dataset(data: DatasetCreate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """创建数据集"""
    dataset_id = str(uuid.uuid4())
    now = get_utc_now()
    
    await db.execute(
        "INSERT INTO datasets (id, user_id, name, description, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
        (dataset_id, current_user["id"], data.name, data.description, now, now)
    )
    
    # 插入初始 items
    if data.items:
        for idx, item in enumerate(data.items):
            item_id = str(uuid.uuid4())
            await db.execute(
                """INSERT INTO dataset_items 
                   (id, dataset_id, messages, expected_answer, variables, order_index, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (item_id, dataset_id, json.dumps(item.messages, ensure_ascii=False),
                 item.expected_answer, json.dumps(item.variables, ensure_ascii=False),
                 idx, now)
            )
            
    await db.commit()
    return {
        "id": dataset_id,
        "name": data.name,
        "description": data.description,
        "item_count": len(data.items),
        "created_at": now,
        "updated_at": now
    }

@router.get("/{dataset_id}", response_model=DatasetDetailResponse)
async def get_dataset(dataset_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """获取单个数据集及其所有条目"""
    cursor = await db.execute("SELECT * FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, current_user["id"]))
    dataset = await cursor.fetchone()
    if not dataset:
        raise HTTPException(status_code=404, detail="数据集不存在或无权限")
        
    cursor = await db.execute("SELECT * FROM dataset_items WHERE dataset_id = ? ORDER BY order_index ASC, created_at ASC", (dataset_id,))
    rows = await cursor.fetchall()
    
    items = []
    for r in rows:
        items.append({
            "id": r["id"],
            "dataset_id": r["dataset_id"],
            "name": r["name"] or "",
            "description": r["description"] or "",
            "messages": json.loads(r["messages"]),
            "expected_answer": r["expected_answer"],
            "variables": json.loads(r["variables"]),
            "system_prompt": r["system_prompt"] if "system_prompt" in r.keys() else "",
            "tools": r["tools"] if "tools" in r.keys() else "",
            "order_index": r["order_index"],
            "created_at": r["created_at"]
        })
        
    return {
        "id": dataset["id"],
        "name": dataset["name"],
        "description": dataset["description"],
        "items": items,
        "created_at": dataset["created_at"],
        "updated_at": dataset["updated_at"]
    }

@router.put("/{dataset_id}", response_model=DatasetResponse)
async def update_dataset(dataset_id: str, data: DatasetUpdate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """更新数据集基础信息"""
    cursor = await db.execute("SELECT * FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, current_user["id"]))
    dataset = await cursor.fetchone()
    if not dataset:
        raise HTTPException(status_code=404, detail="数据集不存在或无权限")
        
    updates = []
    params = []
    if data.name is not None:
        updates.append("name = ?")
        params.append(data.name)
    if data.description is not None:
        updates.append("description = ?")
        params.append(data.description)
        
    if updates:
        now = get_utc_now()
        updates.append("updated_at = ?")
        params.append(now)
        params.append(dataset_id)
        
        await db.execute(f"UPDATE datasets SET {', '.join(updates)} WHERE id = ?", params)
        await db.commit()
        
    cursor = await db.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,))
    row = await cursor.fetchone()
    
    c = await db.execute("SELECT COUNT(*) FROM dataset_items WHERE dataset_id = ?", (dataset_id,))
    count_row = await c.fetchone()
    
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"],
        "item_count": count_row[0] if count_row else 0,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"]
    }

@router.delete("/{dataset_id}")
async def delete_dataset(dataset_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """删除数据集"""
    await db.execute("DELETE FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, current_user["id"]))
    await db.commit()
    return {"status": "ok"}

@router.post("/{dataset_id}/items", response_model=DatasetItemResponse)
async def create_dataset_item(dataset_id: str, data: DatasetItemCreate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """新增数据集条目"""
    cursor = await db.execute("SELECT * FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, current_user["id"]))
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="数据集不存在或无权限")
        
    item_id = str(uuid.uuid4())
    now = get_utc_now()
    
    # 获取当前最大 order_index
    cursor = await db.execute("SELECT MAX(order_index) FROM dataset_items WHERE dataset_id = ?", (dataset_id,))
    row = await cursor.fetchone()
    max_order = row[0] if row and row[0] is not None else -1
    order_index = max_order + 1
    
    await db.execute(
        """INSERT INTO dataset_items 
           (id, dataset_id, name, description, messages, expected_answer, variables, system_prompt, tools, order_index, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (item_id, dataset_id, data.name, data.description, json.dumps(data.messages, ensure_ascii=False),
         data.expected_answer, json.dumps(data.variables, ensure_ascii=False),
         data.system_prompt, data.tools,
         order_index, now)
    )
    # 更新数据集更新时间
    await db.execute("UPDATE datasets SET updated_at = ? WHERE id = ?", (now, dataset_id))
    await db.commit()
    
    return {
        "id": item_id,
        "dataset_id": dataset_id,
        "name": data.name,
        "description": data.description,
        "messages": data.messages,
        "expected_answer": data.expected_answer,
        "variables": data.variables,
        "system_prompt": data.system_prompt,
        "tools": data.tools,
        "order_index": order_index,
        "created_at": now
    }

@router.put("/{dataset_id}/items/{item_id}", response_model=DatasetItemResponse)
async def update_dataset_item(dataset_id: str, item_id: str, data: DatasetItemUpdate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """更新数据集条目"""
    c = await db.execute("SELECT id FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, current_user["id"]))
    if not await c.fetchone():
        raise HTTPException(status_code=403, detail="无权限操作此数据集")

    cursor = await db.execute("SELECT * FROM dataset_items WHERE id = ? AND dataset_id = ?", (item_id, dataset_id))
    item = await cursor.fetchone()
    if not item:
        raise HTTPException(status_code=404, detail="数据集条目不存在")
        
    updates = []
    params = []
    
    if data.name is not None:
        updates.append("name = ?")
        params.append(data.name)
    if data.description is not None:
        updates.append("description = ?")
        params.append(data.description)
    if data.messages is not None:
        updates.append("messages = ?")
        params.append(json.dumps(data.messages, ensure_ascii=False))
    if data.expected_answer is not None:
        updates.append("expected_answer = ?")
        params.append(data.expected_answer)
    if data.variables is not None:
        updates.append("variables = ?")
        params.append(json.dumps(data.variables, ensure_ascii=False))
    if data.system_prompt is not None:
        updates.append("system_prompt = ?")
        params.append(data.system_prompt)
    if data.tools is not None:
        updates.append("tools = ?")
        params.append(data.tools)
        
    if updates:
        params.append(item_id)
        await db.execute(f"UPDATE dataset_items SET {', '.join(updates)} WHERE id = ?", params)
        # 更新数据集更新时间
        await db.execute("UPDATE datasets SET updated_at = ? WHERE id = ?", (get_utc_now(), dataset_id))
        await db.commit()
        
    cursor = await db.execute("SELECT * FROM dataset_items WHERE id = ?", (item_id,))
    row = await cursor.fetchone()
    
    return {
        "id": row["id"],
        "dataset_id": row["dataset_id"],
        "name": row["name"] or "",
        "description": row["description"] or "",
        "messages": json.loads(row["messages"]),
        "expected_answer": row["expected_answer"],
        "variables": json.loads(row["variables"]),
        "system_prompt": row["system_prompt"] if "system_prompt" in row.keys() else "",
        "tools": row["tools"] if "tools" in row.keys() else "",
        "order_index": row["order_index"],
        "created_at": row["created_at"]
    }

@router.delete("/{dataset_id}/items/{item_id}")
async def delete_dataset_item(dataset_id: str, item_id: str, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """删除数据集条目"""
    c = await db.execute("SELECT id FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, current_user["id"]))
    if not await c.fetchone():
        raise HTTPException(status_code=403, detail="无权限操作此数据集")

    await db.execute("DELETE FROM dataset_items WHERE id = ? AND dataset_id = ?", (item_id, dataset_id))
    await db.execute("UPDATE datasets SET updated_at = ? WHERE id = ?", (get_utc_now(), dataset_id))
    await db.commit()
    return {"status": "ok"}
