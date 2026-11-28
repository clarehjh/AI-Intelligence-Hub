"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 16:47:11
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 16:47:28
"""

from sqlalchemy.orm import Session

from app.models.news import News
from app.rag.chunker import split_text
from app.rag.embedding import embed_texts
from app.rag.vector_store import save_chunks


def index_news(db: Session, news_id: int) -> dict:
    """将一篇新闻切分、向量化并写入 Elasticsearch"""

    # 1. 查询新闻
    news = db.get(News, news_id)

    if not news:
        raise ValueError(f"新闻不存在：{news_id}")

    # 2. 获取新闻正文，正文为空时使用摘要
    text = (news.content or "").strip() or (news.summary or "").strip()

    if not text:
        raise ValueError(f"新闻没有可用于索引的正文：{news_id}")

    # 3. 文本切分
    chunks = split_text(text)

    if not chunks:
        raise ValueError("新闻切分后没有有效 Chunk")

    print(f"新闻 {news_id} 切分完成，共 {len(chunks)} 个 Chunk")

    # 4. 向量化
    vectors = embed_texts(chunks)

    print(f"新闻 {news_id} 向量化完成")

    # 5. 写入 Elasticsearch
    save_chunks(
        news_id=news.id,
        title=news.title,
        source=news.source,
        source_category=news.source_category,
        published_at=(news.published_at.isoformat() if news.published_at else None),
        url=news.url,
        chunks=chunks,
        vectors=vectors,
    )

    return {
        "news_id": news.id,
        "chunk_count": len(chunks),
        "success": True,
    }
