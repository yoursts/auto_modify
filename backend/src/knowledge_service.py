"""
知识库服务模块
调用外部知识库 API 检索相关文档
"""

import os
from typing import List, Dict, Any, Optional
import httpx

# 知识库配置
KNOWLEDGE_BASE_URL = os.environ.get("KNOWLEDGE_BASE_URL", "http://192.10.111.61:8082")
DATASET_CODES = os.environ.get("DATASET_CODES", "").split(",") if os.environ.get("DATASET_CODES") else []

# 固定参数
FIXED_SEARCH_MODE = "hybrid_search"
FIXED_SIMILARITY_THRESHOLD = 0.0
FIXED_TOP_K = 3


async def search_knowledge_base(query: str) -> List[Dict[str, Any]]:
    """
    从知识库检索相关文档

    Args:
        query: 查询内容

    Returns:
        文档列表，每个文档包含 description 和 text
    """
    try:
        print(f"[知识库请求] 查询: {query}")
        print(f"[知识库请求] URL: {KNOWLEDGE_BASE_URL}/api/recall")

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
                    "datasetCodes": DATASET_CODES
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
