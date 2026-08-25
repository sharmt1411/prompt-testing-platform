import asyncio
import json
import logging
from datetime import datetime, timezone
import aiosqlite

from backend.database import get_db
from backend.services.template import render_messages
from backend.services.matching import exact_match, similarity_match, llm_judge, hybrid_match
from backend.models.evaluation import EvalResultItem
from backend.routers.chat import get_llm_adapter

logger = logging.getLogger(__name__)

def get_utc_now():
    return datetime.now(timezone.utc).isoformat()

async def update_task_status(db: aiosqlite.Connection, task_id: str, status: str, results: list = None):
    now = get_utc_now()
    if results is not None:
        await db.execute(
            "UPDATE eval_tasks SET status = ?, results = ?, updated_at = ? WHERE id = ?",
            (status, json.dumps([r.model_dump() for r in results], ensure_ascii=False), now, task_id)
        )
    else:
        await db.execute(
            "UPDATE eval_tasks SET status = ?, updated_at = ? WHERE id = ?",
            (status, now, task_id)
        )
    await db.commit()

async def run_eval_task(task_id: str, db_path: str):
    """
    后台执行评测任务
    db_path: 重新连接独立的数据库连接以免在后台任务中复用 session
    """
    try:
        async with aiosqlite.connect(db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # 获取任务详情
            cursor = await db.execute("SELECT * FROM eval_tasks WHERE id = ?", (task_id,))
            task = await cursor.fetchone()
            if not task:
                logger.error(f"评测任务 {task_id} 不存在")
                return
                
            dataset_id = task["dataset_id"]
            model_ids_str = task["model_ids"]
            eval_mode = task["eval_mode"]
            match_type = task["match_type"]
            threshold = task["threshold"]
            llm_judge_model_id = task["llm_judge_model_id"]
            
            model_ids = json.loads(model_ids_str)
            
            # 获取所有参测模型的别名
            model_aliases = {}
            for m_id in model_ids:
                cursor = await db.execute("SELECT name FROM models WHERE id = ?", (m_id,))
                m_row = await cursor.fetchone()
                if m_row:
                    model_aliases[m_id] = m_row["name"]
            
            # 获取评委模型实例
            judge_adapter = None
            if match_type in ["llm", "hybrid"] and llm_judge_model_id:
                try:
                    judge_adapter = await get_llm_adapter(llm_judge_model_id, db, task["user_id"])
                except Exception as e:
                    logger.error(f"获取评委模型失败: {e}")
                    await update_task_status(db, task_id, "failed")
                    return
            
            # 获取数据集条目
            cursor = await db.execute("SELECT * FROM dataset_items WHERE dataset_id = ? ORDER BY order_index ASC", (dataset_id,))
            items = await cursor.fetchall()
            
            all_results = []
            
            # 遍历每一个测试用例
            for item in items:
                item_id = item["id"]
                messages_template = json.loads(item["messages"])
                variables = json.loads(item["variables"])
                expected_fallback = item["expected_answer"] or ""
                
                # 渲染最终 prompt
                rendered_msgs = render_messages(messages_template, variables)
                
                tests_to_run = []
                
                if eval_mode == "last_only":
                    last_assistant_idx = -1
                    for i in range(len(rendered_msgs) - 1, -1, -1):
                        if rendered_msgs[i]["role"] == "assistant":
                            last_assistant_idx = i
                            break
                    if last_assistant_idx != -1:
                        prompt_msgs = rendered_msgs[:last_assistant_idx]
                        expected_ans = rendered_msgs[last_assistant_idx]["content"]
                        tests_to_run.append((prompt_msgs, expected_ans, item_id))
                    else:
                        tests_to_run.append((rendered_msgs, expected_fallback, item_id))
                elif eval_mode == "full_conversation":
                    turn = 1
                    for i in range(len(rendered_msgs)):
                        if rendered_msgs[i]["role"] == "assistant":
                            prompt_msgs = rendered_msgs[:i]
                            expected_ans = rendered_msgs[i]["content"]
                            tests_to_run.append((prompt_msgs, expected_ans, f"{item_id}_turn{turn}"))
                            turn += 1
                    if not tests_to_run:
                        tests_to_run.append((rendered_msgs, expected_fallback, item_id))
                
                for prompt_msgs, c_expected, c_item_id in tests_to_run:
                    from backend.services.llm.base import ChatMessage
                    chat_messages = [
                        ChatMessage(
                            role=m["role"],
                            content=m.get("content") or "",
                            reasoning_content=m.get("reasoning_content"),
                            tool_calls=m.get("tool_calls"),
                            tool_call_id=m.get("tool_call_id"),
                            name=m.get("name")
                        ) for m in prompt_msgs
                    ]
                    
                    # 对每个模型并发请求
                    async def test_model(model_id: str, p_msgs: list, c_exp: str, sub_id: str, raw_prompt_msgs: list):
                        try:
                            # 提取参数覆盖
                            temp_override = task["temperature"] if "temperature" in task.keys() else None
                            topp_override = task["top_p"] if "top_p" in task.keys() else None
                            thinking_override = bool(task["thinking"]) if "thinking" in task.keys() and task["thinking"] is not None else None
                            
                            adapter = await get_llm_adapter(
                                model_id, 
                                db, 
                                task["user_id"],
                                override_temp=temp_override, 
                                override_top_p=topp_override, 
                                override_thinking=thinking_override
                            )
                            # 发起请求
                            resp = await adapter.chat(p_msgs)
                            output = resp.content
                            stats = resp.stats.to_dict() if resp.stats else {}
                            
                            # 执行评判
                            if match_type == "exact":
                                match_res = exact_match(output, c_exp)
                            elif match_type == "similarity":
                                match_res = similarity_match(output, c_exp, threshold)
                            elif match_type == "llm":
                                match_res = await llm_judge(output, c_exp, judge_adapter)
                            elif match_type == "hybrid":
                                match_res = await hybrid_match(output, c_exp, judge_adapter)
                            else:
                                match_res = exact_match(output, c_exp) # 默认降级
                                
                            return EvalResultItem(
                                item_id=sub_id,
                                model_id=model_id,
                                model_name=model_aliases.get(model_id, adapter.model_name),
                                output=output,
                                expected=c_exp,
                                match_type=match_type,
                                score=match_res.score,
                                passed=match_res.passed,
                                reason=match_res.reason,
                                stats=stats,
                                prompt_msgs=raw_prompt_msgs
                            )
                        except Exception as e:
                            logger.error(f"模型 {model_id} 在用例 {sub_id} 上出错: {e}")
                            return EvalResultItem(
                                item_id=sub_id,
                                model_id=model_id,
                                model_name=model_aliases.get(model_id, model_id),
                                output=f"Error: {str(e)}",
                                expected=c_exp,
                                match_type=match_type,
                                score=0.0,
                                passed=False,
                                reason=f"请求或评测抛出异常: {str(e)}",
                                stats={},
                                prompt_msgs=raw_prompt_msgs
                            )

                    # 并行执行所有模型
                    tasks = [test_model(mid, chat_messages, c_expected, c_item_id, prompt_msgs) for mid in model_ids]
                    results = await asyncio.gather(*tasks)
                    all_results.extend(results)
                
            # 完成所有测试，保存结果
            await update_task_status(db, task_id, "completed", results=all_results)
            
    except Exception as e:
        logger.error(f"执行评测任务 {task_id} 整体出错: {e}")
        try:
            async with aiosqlite.connect(db_path) as db:
                await update_task_status(db, task_id, "failed")
        except:
            pass
