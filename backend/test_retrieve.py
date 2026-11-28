"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 20:40:03
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 20:40:14
"""

from app.rag.retriever import retrieve

query = "哪个开源项目可以让 AI Agent 操作电脑？"

results = retrieve(
    query=query,
    retrieve_top_k=10,
    final_top_k=5,
)

for rank, item in enumerate(results, start=1):
    print("=" * 50)
    print("最终排名：", rank)
    print("新闻标题：", item["title"])
    print("Chunk ID：", item["chunk_id"])
    print("RRF 分数：", item["rrf_score"])
    print("Rerank 分数：", item["rerank_score"])
    print("内容：", item["content"])
