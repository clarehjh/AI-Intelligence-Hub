"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-27 17:15:51
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 17:16:06
"""

from app.rag.es_client import es_client
from app.rag.vector_store import INDEX_NAME
from app.rag.reranker import rerank

def bm25_search(query: str, top_k: int = 10) -> list[dict]:
    """使用 BM25 进行关键词检索"""

    response = es_client.search(
        index=INDEX_NAME,
        query={"match": {"content": query}},
        size=top_k,
    )

    results = []

    for hit in response["hits"]["hits"]:
        source = hit["_source"]

        results.append(
            {
                "chunk_id": hit["_id"],
                "score": hit["_score"],
                "news_id": source["news_id"],
                "title": source["title"],
                "content": source["content"],
                "source": source["source"],
                "url": source["url"],
            }
        )

    return results


from app.rag.embedding import embed_texts


def vector_search(query: str, top_k: int = 10) -> list[dict]:
    """使用向量相似度进行语义检索"""

    # 1. 将用户问题转换为向量
    query_vector = embed_texts([query])[0]

    # 2. 在 ES 中进行向量检索
    response = es_client.search(
        index=INDEX_NAME,
        knn={
            "field": "embedding",
            "query_vector": query_vector,
            "k": top_k,
            "num_candidates": 100,
        },
        size=top_k,
    )

    # 3. 整理检索结果
    results = []

    for hit in response["hits"]["hits"]:
        source = hit["_source"]

        results.append(
            {
                "chunk_id": hit["_id"],
                "score": hit["_score"],
                "news_id": source["news_id"],
                "title": source["title"],
                "content": source["content"],
                "source": source["source"],
                "url": source["url"],
            }
        )

    return results


def rrf_fusion(
    bm25_results: list[dict],
    vector_results: list[dict],
    c: int = 60,
    top_k: int = 10,
) -> list[dict]:
    """融合 BM25 和向量检索结果"""

    fused_results = {}

    # 分别处理两路检索结果
    for results in (bm25_results, vector_results):

        for rank, item in enumerate(results, start=1):
            chunk_id = item["chunk_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    **item,
                    "rrf_score": 0,
                }

            # RRF：根据排名计算融合分数
            fused_results[chunk_id]["rrf_score"] += 1 / (c + rank)

    # 按融合分数降序排列Lambda 匿名函数，它的作用是告诉 sorted()：按照每条数据的 rrf_score 字段进行排序。
    ranked_results = sorted(
        fused_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True,
    )

    return ranked_results[:top_k]


def hybrid_search(query: str, top_k: int = 10) -> list[dict]:
    bm25_results = bm25_search(query, top_k=top_k)
    vector_results = vector_search(query, top_k=top_k)

    return rrf_fusion(
        bm25_results,
        vector_results,
        top_k=top_k,
    )

def retrieve(
    query: str,
    retrieve_top_k: int = 10,
    final_top_k: int = 5,
) -> list[dict]:
    # 第一步：BM25 + Vector + RRF
    candidates = hybrid_search(
        query,
        top_k=retrieve_top_k,
    )

    # 第二步：Rerank 重排序
    results = rerank(
        query=query,
        documents=candidates,
        top_k=final_top_k,
    )

    return results