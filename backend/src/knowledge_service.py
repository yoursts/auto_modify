"""
知识库服务模块
调用外部知识库 API 检索相关文档
"""

import os
from typing import List, Dict, Any, Optional
import httpx
from dotenv import load_dotenv

# 加载 .env 环境变量
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)

# 知识库配置
KNOWLEDGE_BASE_URL = os.environ.get("KNOWLEDGE_BASE_URL", "http://192.10.111.61:8082")

# 大模型配置（用于菜单提取）
LLM_API_URL = os.environ.get("LLM_API_URL", "")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4")

# 固定参数
FIXED_SEARCH_MODE = "hybrid_search"
FIXED_SIMILARITY_THRESHOLD = 0.0
FIXED_TOP_K = 3


def build_dataset_codes(engine_name: str) -> List[str]:
    """
    根据工程名称组装 dataset_codes
    例如：ipgs -> ipgs_docs
    """
    if not engine_name:
        return []
    return [f"{engine_name}_docs"]


async def search_knowledge_base(query: str, engine_name: str = "") -> List[Dict[str, Any]]:
    """
    从知识库检索相关文档

    Args:
        query: 查询内容
        engine_name: 工程名称，用于构建 dataset_codes

    Returns:
        文档列表，每个文档包含 description 和 text
    """
    try:
        print(f"[知识库请求] 查询: {query}")
        print(f"[知识库请求] URL: {KNOWLEDGE_BASE_URL}/api/recall")

        # 根据工程名称构建 dataset_codes
        dataset_codes = build_dataset_codes(engine_name)
        print(f"[知识库请求] dataset_codes: {dataset_codes}")

        # 检查知识库地址是否配置
        if not KNOWLEDGE_BASE_URL:
            print("[知识库提示] 如需使用知识库，请设置环境变量 KNOWLEDGE_BASE_URL")
            return []

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{KNOWLEDGE_BASE_URL}/api/recall",
                json={
                    "query": query,
                    "searchMode": FIXED_SEARCH_MODE,
                    "similarityThreshold": FIXED_SIMILARITY_THRESHOLD,
                    "top_k": FIXED_TOP_K,
                    "datasetCodes": dataset_codes
                },
                timeout=20.0  # 缩短超时时间，避免长时间等待
            )

        print(f"[知识库响应] 状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            documents = []

            for item in result.get("data", []):
                text_content = item.get("text", "")
                # 从 text 中提取 description
                description = extract_description_from_text(text_content)

                documents.append({
                    "description": description,
                    "text": text_content
                })

            print(f"[知识库响应] 检索到 {len(documents)} 个文档")
            return documents
        else:
            print(f"[知识库错误] 状态码: {response.status_code}, 内容: {response.text}")
            return []

    except Exception as e:
        print(f"[知识库错误] {str(e)}")
        return []


def extract_menu_from_query(query: str) -> Optional[str]:
    """
    从查询中提取菜单名称

    支持的格式：
    - 菜单:xxxx,
    - 菜单xxxx,
    - xxx菜单,

    Args:
        query: 查询内容

    Returns:
        提取的菜单名称，如果未匹配则返回 None
    """
    import re

    # patterns = [
    #     r'菜单:(.+?),',
    #     r'菜单(.+?),',
    #     r'(.+?)菜单,'
    # ]

    # for pattern in patterns:
    #     match = re.search(pattern, query)
    #     if match:
    #         menu_name = match.group(1).strip()
    #         if menu_name:
    #             return menu_name
    pattern = r'(?:菜单:|菜单)?([^,]+?)(?:菜单)?,'
    match = re.search(pattern, query)
    
    if match:
        menu_name = match.group(1).strip()
        # 过滤空值和无效内容
        if menu_name and len(menu_name) > 1:
            return menu_name
    return None

    return None


async def extract_menu_with_llm(query: str) -> Optional[str]:
    """
    调用大模型从需求中提取菜单名称

    Args:
        query: 需求描述

    Returns:
        提取的菜单名称，如果找不到则返回 None
    """
    if not LLM_API_URL:
        print("[LLM提示] 如需使用大模型，请设置环境变量 LLM_API_URL")
        return None

    try:
        print(f"[LLM请求] 正在分析需求提取菜单...")

        prompt = f"""请分析以下需求描述，提取其中涉及的菜单名称。

需求描述：
{query}

要求：
1. 如果需求中明确提到了某个菜单（例如：用户管理菜单、订单列表菜单等），请直接返回菜单名称
2. 如果需求中没有提到任何菜单，请返回"找不到菜单"
3. 只返回菜单名称或"找不到菜单"，不要返回其他内容

请回答："""

        async with httpx.AsyncClient() as client:
            headers = {}
            if LLM_API_KEY:
                headers["Authorization"] = f"Bearer {LLM_API_KEY}"

            response = await client.post(
                LLM_API_URL,
                json={
                    "model": LLM_MODEL,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 200
                },
                headers=headers,
                timeout=30.0
            )

        if response.status_code == 200:
            result = response.json()
            content = result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

            print(f"[LLM响应] {content}")

            if "找不到菜单" in content:
                return None

            return content
        else:
            print(f"[LLM错误] 状态码: {response.status_code}, 内容: {response.text}")
            return None

    except Exception as e:
        print(f"[LLM错误] {str(e)}")
        return None


async def search_knowledge_base_with_menu_extraction(query: str, engine_name: str = "") -> tuple[Optional[str], List[Dict[str, Any]]]:
    """
    带菜单提取的知识库检索

    流程：
    1. 尝试从需求中直接提取菜单名称（正则匹配）
    2. 如果提取失败，调用大模型提取菜单名称
    3. 如果找到菜单，使用菜单名称查询知识库
    4. 如果找不到菜单，返回 None 和空文档列表

    Args:
        query: 查询内容（需求描述）
        engine_name: 工程名称，用于构建 dataset_codes

    Returns:
        (菜单名称, 文档列表) 元组
        - 菜单名称：找到的菜单名称，未找到则为 None
        - 文档列表：知识库检索结果，未找到菜单时为空列表
    """
    print(f"[菜单提取] 开始分析需求...")

    menu_name = extract_menu_from_query(query)
    if menu_name:
        print(f"[菜单提取] 通过正则匹配找到菜单: {menu_name}")
    else:
        print(f"[菜单提取] 正则匹配未找到菜单，调用大模型分析...")
        menu_name = await extract_menu_with_llm(query)

    if not menu_name:
        print(f"[菜单提取] 未找到相关菜单，将使用无知识库文档流程")
        return None, []

    print(f"[菜单提取] 使用菜单名称查询知识库: {menu_name}")
    documents = await search_knowledge_base(menu_name, engine_name)

    return menu_name, documents


def extract_description_from_text(text: str) -> str:
    """
    从 text 中提取 description 字段

    查找格式：description: xxx 或 "description": "xxx"
    """
    import re

    patterns = [
        r'[\n\r]description:\s*(.+?)(?:\n|$)',
        r'[\n\r]"description":\s*"(.+?)"',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            description = match.group(1).strip()
            description = description.replace('\\n', '\n').replace('\\t', '\t')
            return description

    # 如果没找到，返回前 200 字符
    return text[:200] + "..." if len(text) > 200 else text
