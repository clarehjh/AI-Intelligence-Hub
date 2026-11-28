"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 17:47:03
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 17:47:15
"""

from app.rag.retriever import bm25_search, vector_search, rrf_fusion

query = "哪个开源项目可以让 AI Agent 操作电脑？"

bm25_results = bm25_search(query, top_k=10)
vector_results = vector_search(query, top_k=10)

results = rrf_fusion(
    bm25_results,
    vector_results,
    top_k=5,
)

for item in results:
    print("=" * 50)
    print("新闻标题：", item["title"])
    print("Chunk ID：", item["chunk_id"])
    print("RRF 分数：", item["rrf_score"])
    print("内容：", item["content"])
