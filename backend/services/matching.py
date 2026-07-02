import json
import difflib
from typing import Tuple, Dict, Any

from backend.services.llm.base import BaseLLMAdapter, ChatMessage

class MatchResult:
    def __init__(self, passed: bool, score: float, reason: str = "", details: Dict[str, Any] = None):
        self.passed = passed
        self.score = score
        self.reason = reason
        self.details = details or {}

def exact_match(output: str, expected: str) -> MatchResult:
    """完全匹配"""
    output = output.strip()
    expected = expected.strip()
    passed = (output == expected)
    score = 1.0 if passed else 0.0
    return MatchResult(passed=passed, score=score, reason="完全匹配" if passed else "不匹配")


def similarity_match(output: str, expected: str, threshold: float = 0.9) -> MatchResult:
    """相似度匹配 (使用 difflib SequenceMatcher 计算编辑距离比例)"""
    output = output.strip()
    expected = expected.strip()
    
    if not output and not expected:
        return MatchResult(passed=True, score=1.0, reason="均为空")
        
    score = difflib.SequenceMatcher(None, output, expected).ratio()
    passed = score >= threshold
    
    reason = f"相似度为 {score:.2f} (阈值 {threshold})"
    return MatchResult(passed=passed, score=score, reason=reason)


async def llm_judge(output: str, expected: str, llm: BaseLLMAdapter) -> MatchResult:
    """LLM 评委匹配"""
    output = output.strip()
    expected = expected.strip()
    
    prompt = f"""你是一个客观、严谨的 AI 评委。请根据[预期答案]评估大模型的[实际输出]。
重点关注：实际输出是否包含了预期答案的核心事实、语义和意图，不必苛求字面完全一致。

[预期答案]:
{expected}

[实际输出]:
{output}

请判断实际输出是否符合预期。你必须以严格的 JSON 格式响应，不要包含任何其他文字或 Markdown 标记。格式如下：
{{
  "passed": true 或者 false (符合预期为 true，不符合为 false),
  "score": 0.0到1.0的浮点数评分 (1.0表示完美符合，0.0表示完全不符合),
  "reason": "你的评判理由"
}}
"""
    
    messages = [
        ChatMessage(role="system", content="你是一个输出 JSON 的评委助手。"),
        ChatMessage(role="user", content=prompt)
    ]
    
    try:
        # 强制温度降到 0 以获得更确定的结果
        original_temp = llm.temperature
        llm.temperature = 0.0
        
        response = await llm.chat(messages)
        
        # 恢复温度
        llm.temperature = original_temp
        
        content = response.content.strip()
        # 清理可能存在的 markdown 代码块包裹
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        result = json.loads(content.strip())
        
        passed = bool(result.get("passed", False))
        score = float(result.get("score", 0.0))
        reason = str(result.get("reason", ""))
        
        return MatchResult(passed=passed, score=score, reason=reason)
        
    except Exception as e:
        return MatchResult(passed=False, score=0.0, reason=f"LLM评委执行出错: {str(e)}")


async def hybrid_match(output: str, expected: str, llm: BaseLLMAdapter) -> MatchResult:
    """混合匹配：先进行完全匹配，如果失败再使用 LLM 评委"""
    # 第一步：完全匹配
    exact_res = exact_match(output, expected)
    if exact_res.passed:
        exact_res.reason = "完全匹配(快速通过)"
        return exact_res
        
    # 第二步：LLM评委
    llm_res = await llm_judge(output, expected, llm)
    llm_res.reason = f"降级到LLM评判: {llm_res.reason}"
    return llm_res
