"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 22:21:14
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 22:21:30
"""

from app.rag.rag_qa import rag_qa

query = "Linger 是什么项目？它有哪些核心能力？"

result = rag_qa(query)

print("问题：", result["query"])

print("\n回答：")
print(result["answer"])

print("\n引用资料：")
for source in result["sources"]:
    print("标题：", source["title"])
    print("Chunk ID：", source["chunk_id"])
    print("URL：", source["url"])
    print("Rerank 分数：", source["rerank_score"])
    print("-" * 50)
