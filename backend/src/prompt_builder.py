"""
Prompt 构建模块
根据工单、工程、知识库文档组装 OpenCode Prompt
"""

from typing import List, Dict, Any


def build_prompt(
    project_name: str,
    engine_name: str,
    ticket_title: str,
    ticket_content: str,
    work_directory: str,
    matched_docs: List[Dict[str, Any]]
) -> str:
    """
    组装 OpenCode Prompt

    Args:
        project_name: 项目名称
        engine_name: 工程名称
        ticket_title: 工单标题
        ticket_content: 工单详细内容
        work_directory: 工作目录
        matched_docs: 匹配的知识库文档

    Returns:
        组装好的 Prompt
    """
    # 构建参考文档部分
    docs_section = ""
    if matched_docs:
        docs_section = "\n\n## 参考文档\n\n"
        for i, doc in enumerate(matched_docs, 1):
            #description = doc.get("description", "")
            text = doc.get("text", "")
            docs_section += f"{i}. {text}\n"

    prompt = f"""
    调用skill: dev-code-modifier-auto 
    注意:所有修改内容需要拉取git分支,在分支上修改,禁止直接修改主分支   
    请帮我修改代码实现以下需求：
    ## 项目信息
    - 工程名称：{engine_name}
    - 工作目录：{work_directory}

## 需求描述
{ticket_content}
{docs_section}

## 要求
根据需求修改代码，保持代码质量和可读性
遵循项目的编码规范和架构设计
确保修改后的代码可以正常运行

请开始修改代码。
"""
    return prompt


def build_simple_prompt(
    project_name: str,
    engine_name: str,
    requirement: str,
    work_directory: str
) -> str:
    """
    构建简单 Prompt（无知识库文档时）

    Args:
        project_name: 项目名称
        engine_name: 工程名称
        requirement: 需求描述
        work_directory: 工作目录

    Returns:
        组装好的 Prompt
    """
    prompt = f"""
调用skill: dev-code-modifier-auto 
注意:所有修改内容需要拉取git分支,在分支上修改,禁止直接修改主分支   
请帮我修改代码实现以下需求：

- 工程名称：{engine_name}
- 工作目录：{work_directory}

需求：
{requirement}

请根据需求修改代码，遵循项目的编码规范。
"""
    return prompt
