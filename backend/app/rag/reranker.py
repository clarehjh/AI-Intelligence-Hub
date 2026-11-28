"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 18:08:32
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 18:13:27
"""

import requests

from app.config import settings


def rerank(
    query: str,
    documents: list[dict],
    top_k: int = 5,
) -> list[dict]:
    if not documents:
        return []

    # 提取候选 Chunk 的文本
    texts = [item["content"] for item in documents]

    # 调用 DashScope Rerank API
    response = requests.post(
        url=f"{settings.RERANK_BASE_URL}/reranks",
        headers={
            "Authorization": f"Bearer {settings.LLM_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": settings.RERANK_MODEL,
            "query": query,
            "documents": texts,
            "top_n": min(top_k, len(texts)),
            "return_documents": False,
        },
        timeout=30,
    )

    response.raise_for_status()
    data = response.json()

    # 根据模型返回的原始文档下标，恢复完整 Chunk 信息
    results = []

    for item in data["results"]:
        original = documents[item["index"]]

        results.append(
            {
                **original,
                "rerank_score": item["relevance_score"],
            }
        )

    return results
