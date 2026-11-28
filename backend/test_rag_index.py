"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 17:09:58
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 17:10:10
"""

from app.database.connection import SessionLocal
from app.rag.rag_service import index_news

db = SessionLocal()

try:
    # 先找一篇有正文的新闻
    from app.models.news import News

    news = db.query(News).filter(News.content.isnot(None)).first()

    if not news:
        print("没有找到有正文的新闻")
    else:
        print(f"准备处理新闻：{news.id} - {news.title}")

        result = index_news(db, news.id)

        print("RAG 入库结果：", result)

finally:
    db.close()
