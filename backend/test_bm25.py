"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 17:23:33
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 17:23:46
"""

from app.rag.retriever import bm25_search

results = bm25_search("DeepSeek Agent 创业项目")

for item in results:
    print("=" * 50)
    print("新闻标题：", item["title"])
    print("相关性分数：", item["score"])
    print("内容：", item["content"])
