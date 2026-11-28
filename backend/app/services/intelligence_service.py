"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-28 20:43:38
LastEditors: Huangjiahui
LastEditTime: 2026-11-28 20:43:49
"""

from collections.abc import Callable

from app.rag.evaluator import OpenAIQualityEvaluator
from app.rag.generator import (
    extract_citation_ids,
    generate_answer,
)
from app.rag.retrieval_loop import retrieve_until_relevant
from app.rag.retriever import retrieve


class IntelligenceService:
    def __init__(
        self,
        retrieve_fn: Callable = retrieve,
        generate_fn: Callable = generate_answer,
        evaluator=None,
    ):
        self.retrieve_fn = retrieve_fn
        self.generate_fn = generate_fn
          # 1. 检索并重排序
        self.evaluator = evaluator or OpenAIQualityEvaluator()

    def answer(self, query: str) -> dict:
        retrieval_result = retrieve_until_relevant(
            question=query,
            query=query,
            retrieve=lambda current_query: self.retrieve_fn(
                query=current_query,
                retrieve_top_k=10,
                final_top_k=5,
            ),
            grade_hits=self.evaluator.grade_hits,
            rewrite_query=self.evaluator.rewrite_after_retrieve,
        )

        documents = retrieval_result.hits
    # 2. 根据检索结果生成答案
        if not retrieval_result.eval.ok:
            if retrieval_result.eval.reason == "error":
                answer = "当前检索服务暂时不可用，无法确认答案。"
            else:
                answer = "没有找到足够相关的资料，暂时无法回答。"
        else:
            answer = self.generate_fn(
                query=query,
                documents=documents,
            )
    # 提取回答中有效的引用编号
        citation_ids = extract_citation_ids(
            answer=answer,
            document_count=len(documents),
        )
    # 只返回回答中实际引用的资料
        sources = [
            {
                "title": documents[index - 1]["title"],
                "url": documents[index - 1]["url"],
                "chunk_id": documents[index - 1]["chunk_id"],
                "rerank_score": documents[index - 1]["rerank_score"],
                "citation_id": index,
            }
            for index in citation_ids
        ]
    # 3. 返回答案和引用资料
        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "retrieval": {
                "used_query": retrieval_result.used_query,
                "retrieve_count": retrieval_result.retrieve_count,
                "eval": {
                    "ok": retrieval_result.eval.ok,
                    "reason": retrieval_result.eval.reason,
                    "text": retrieval_result.eval.text,
                    "retried": retrieval_result.eval.retried,
                    "query": retrieval_result.eval.query,
                    "retry_query": retrieval_result.eval.retry_query,
                },
            },
        }
