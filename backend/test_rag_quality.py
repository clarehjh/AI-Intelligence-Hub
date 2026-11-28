import unittest
from unittest.mock import patch

from app.rag.quality_models import HitGrade


def make_document(title: str) -> dict:
    return {
        "title": title,
        "url": "https://example.com",
        "chunk_id": "chunk-1",
        "content": "测试资料内容",
        "rerank_score": 0.9,
    }


class FakeEvaluator:
    def __init__(self):
        self.grade_calls = []
        self.rewrite_calls = []

    def grade_hits(self, question, hits):
        self.grade_calls.append(hits)

        if hits[0]["title"] == "改写后资料":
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

    def rewrite_after_retrieve(
        self,
        question,
        previous_query,
        grade,
        hits,
    ):
        self.rewrite_calls.append(previous_query)
        return "改写后的问题"


class RagQualityTests(unittest.TestCase):
    @patch("app.rag.rag_qa.generate_answer")
    @patch("app.rag.rag_qa.OpenAIQualityEvaluator")
    @patch("app.rag.rag_qa.retrieve")
    def test_rag_qa_rewrites_and_retrieves_again(
        self,
        mock_retrieve,
        mock_evaluator_class,
        mock_generate_answer,
    ):
        evaluator = FakeEvaluator()
        mock_evaluator_class.return_value = evaluator

        mock_retrieve.side_effect = [
            [make_document("第一次无关资料")],
            [make_document("改写后资料")],
        ]

        mock_generate_answer.return_value = "最终答案 [1]"

        from app.rag.rag_qa import rag_qa

        result = rag_qa("用户原问题")

        self.assertEqual(mock_retrieve.call_count, 2)
        self.assertEqual(
            evaluator.rewrite_calls,
            ["用户原问题"],
        )
        self.assertEqual(result["retrieval"]["retrieve_count"], 2)
        self.assertEqual(result["retrieval"]["eval"]["reason"], "retried_ok")
        self.assertEqual(result["answer"], "最终答案 [1]")

    @patch("app.rag.rag_qa.generate_answer")
    @patch("app.rag.rag_qa.OpenAIQualityEvaluator")
    @patch("app.rag.rag_qa.retrieve")
    def test_rag_qa_stops_after_first_relevant_result(
        self,
        mock_retrieve,
        mock_evaluator_class,
        mock_generate_answer,
    ):
        class RelevantEvaluator:
            def grade_hits(self, question, hits):
                return HitGrade(
                    ok=True,
                    reason="relevant",
                    text="资料切题",
                )

            def rewrite_after_retrieve(self, *args):
                raise AssertionError("不应该执行 Query Rewrite")

        mock_evaluator_class.return_value = RelevantEvaluator()
        mock_retrieve.return_value = [make_document("相关资料")]
        mock_generate_answer.return_value = "答案 [1]"

        from app.rag.rag_qa import rag_qa

        result = rag_qa("用户问题")

        self.assertEqual(mock_retrieve.call_count, 1)
        self.assertEqual(result["retrieval"]["retrieve_count"], 1)
        self.assertEqual(result["retrieval"]["eval"]["reason"], "ok")
        self.assertEqual(result["answer"], "答案 [1]")


if __name__ == "__main__":
    unittest.main()
