"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 17:42:11
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 17:42:24
"""

from app.rag.retriever import vector_search

query = "哪个开源项目可以让 AI Agent 操作电脑？"

results = vector_search(query, top_k=5)

for item in results:
    print("=" * 50)
    print("新闻标题：", item["title"])
    print("相似度分数：", item["score"])
    print("内容：", item["content"])
