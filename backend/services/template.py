import re
from typing import List, Dict, Any

def render_messages(messages: List[Dict[str, str]], variables: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    基于模板变量渲染 messages 列表
    示例: 
      messages = [{"role": "user", "content": "Hello, {{name}}!"}]
      variables = {"name": "Alice"}
      返回 -> [{"role": "user", "content": "Hello, Alice!"}]
    """
    if not variables:
        return messages

    rendered_messages = []
    
    # 定义正则来匹配 {{var_name}}
    pattern = re.compile(r'\{\{\s*([a-zA-Z0-9_]+)\s*\}\}')
    
    for msg in messages:
        content = msg.get("content", "")
        role = msg.get("role", "")
        
        # 替换匹配到的变量
        def replacer(match):
            var_name = match.group(1)
            # 如果变量不存在，保留原样或者替换为空字符串？这里选择原样保留，以防误杀
            return str(variables.get(var_name, match.group(0)))
            
        new_content = pattern.sub(replacer, content)
        rendered_messages.append({"role": role, "content": new_content})
        
    return rendered_messages
