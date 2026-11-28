"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-28 19:24:51
LastEditors: Huangjiahui
LastEditTime: 2026-11-28 19:25:05
"""

import unittest

from app.rag.quality_models import HitGrade
from app.rag.retrieval_loop import retrieve_until_relevant


class RetrievalLoopTests(unittest.TestCase):
    def test_relevant_stops_after_first_retrieval(self):
        calls = []

        def fake_retrieve(query):
            calls.append(query)
            return [{"title": "相关资料"}]

        result = retrieve_until_relevant(
            question="用户问题",
            query="用户问题",
            retrieve=fake_retrieve,
            grade_hits=lambda question, hits: HitGrade(
                ok=True,
                reason="relevant",
                text="资料切题",
            ),
            rewrite_query=lambda *args: "不应该执行",
        )

        self.assertEqual(calls, ["用户问题"])
        self.assertEqual(result.retrieve_count, 1)
        self.assertTrue(result.eval.ok)
        self.assertEqual(len(result.hits), 1)

    def test_irrelevant_rewrites_and_retrieves_again(self):
        calls = []

        def fake_retrieve(query):
            calls.append(query)
            return [{"title": query}]

        def fake_grade(question, hits):
            if hits[0]["title"] == "改写后的问题":
                return HitGrade(
                    ok=True,
                    reason="relevant",
                    text="改写后资料切题",
                )

            return HitGrade(
                ok=False,
                reason="irrelevant",
                text="第一次资料不相关",
            )

        result = retrieve_until_relevant(
            question="用户问题",
            query="第一次查询",
            retrieve=fake_retrieve,
            grade_hits=fake_grade,
            rewrite_query=lambda *args: "改写后的问题",
        )

        self.assertEqual(
            calls,
            ["第一次查询", "改写后的问题"],
        )
        self.assertEqual(result.retrieve_count, 2)
        self.assertTrue(result.eval.ok)
        self.assertEqual(result.eval.reason, "retried_ok")

    def test_retrieval_error_stops_without_retry(self):
        calls = []

        def broken_retrieve(query):
            calls.append(query)
            raise RuntimeError("Elasticsearch 连接失败")

        result = retrieve_until_relevant(
            question="用户问题",
            query="用户问题",
            retrieve=broken_retrieve,
            grade_hits=lambda question, hits: HitGrade(
                ok=True,
                reason="relevant",
                text="不会执行",
            ),
            rewrite_query=lambda *args: "不会执行",
        )

        self.assertEqual(calls, ["用户问题"])
        self.assertEqual(result.retrieve_count, 1)
        self.assertEqual(result.eval.reason, "error")
        self.assertFalse(result.hits)


if __name__ == "__main__":
    unittest.main()
