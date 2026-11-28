"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-22 16:07:20
LastEditors: Huangjiahui
LastEditTime: 2026-11-28 20:35:07
"""

"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-22 16:07:20
LastEditors: Huangjiahui
LastEditTime: 2026-11-22 16:07:35
"""

from openai import OpenAI

from app.config import settings


def get_embedding_client():
    if not settings.LLM_API_KEY:
        raise RuntimeError("未配置 LLM_API_KEY")

    return OpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    """将多个文本转换为向量"""

    if not texts:
        return []

    response =  get_embedding_client().embeddings.create(
        model="text-embedding-v3",
        input=texts,
        dimensions=1024,
    )

    # 按原始文本顺序返回向量
    return [item.embedding for item in response.data]
