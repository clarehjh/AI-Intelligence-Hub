import json
from typing import Any

from app.config import settings
from app.rag.quality_models import HitGrade


GRADE_PROMPT = """
你是检索结果质量评估器。判断命中资料能否回答用户问题。

- relevant=true：资料与问题是同一主题，并且能够支撑回答
- relevant=false：只是关键词沾边，或实际是另一件事
- 只能根据提供的资料判断
- 不要假设资料库中还有其他内容

只输出 JSON：
{
  "relevant": true,
  "reason": "一句中文原因"
}
"""


REWRITE_PROMPT = """
你是检索词改写器。上次检索不足，请针对用户原问题换一种问法。

- 紧扣用户原问题
- 不要重复上次检索词
- 可以补充同义词、核心实体和领域词
- 不要编造条款号、专有名词或事实
- 一句中文，尽量不超过 40 字

只输出 JSON：
{
  "query": "新的检索词"
}
"""


def summarize_hits(hits: list[dict], limit: int = 5) -> str:
    rows = []

    for index, hit in enumerate(hits[:limit], start=1):
        title = hit.get("title", "无标题")
        content = str(hit.get("content", "")).strip()
        score = hit.get("rerank_score", hit.get("score", "-"))

        rows.append(
            f"{index}. {title}（分数={score}）\n{content}"
        )

    return "\n".join(rows)


def distinct_query(next_query: str, previous_query: str) -> str:
    next_query = " ".join(next_query.split()).strip()
    previous_query = " ".join(previous_query.split()).strip()

    if not next_query:
        return ""

    if next_query == previous_query:
        return ""

    return next_query


class OpenAIQualityEvaluator:
    def __init__(self) -> None:
        self.client: Any | None = None

        if settings.LLM_API_KEY:
            from openai import OpenAI

            self.client = OpenAI(
                api_key=settings.LLM_API_KEY,
                base_url=settings.LLM_BASE_URL,
                max_retries=0,
            )

    def _json_call(self, system_prompt: str, user_prompt: str) -> dict:
        if self.client is None:
            raise RuntimeError("未配置 LLM_API_KEY")

        response = self.client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content or "{}"
        return json.loads(content)

    def grade_hits(
        self,
        question: str,
        hits: list[dict],
    ) -> HitGrade:
        if not hits:
            return HitGrade(
                ok=False,
                reason="empty",
                text="未检索到资料",
            )

        if self.client is None:
            return HitGrade(
                ok=True,
                reason="relevant",
                text="有召回（未配置评估模型）",
            )

        try:
            result = self._json_call(
                GRADE_PROMPT,
                f"用户问题：{question}\n\n命中资料：\n{summarize_hits(hits)}",
            )

            relevant = bool(result.get("relevant"))
            reason = str(
                result.get("reason")
                or ("资料切题" if relevant else "资料不切题")
            )

            return HitGrade(
                ok=relevant,
                reason="relevant" if relevant else "irrelevant",
                text=reason,
            )

        except Exception as exc:
            return HitGrade(
                ok=True,
                reason="relevant",
                text=f"评估失败，按有召回处理：{exc}",
            )

    def rewrite_after_retrieve(
        self,
        question: str,
        previous_query: str,
        grade: HitGrade,
        hits: list[dict],
    ) -> str:
        fallback = distinct_query(question, previous_query)

        if self.client is None:
            return fallback

        try:
            hit_text = summarize_hits(hits, limit=3) if hits else "上次无命中。"

            result = self._json_call(
                REWRITE_PROMPT,
                (
                    f"用户问题：{question}\n"
                    f"上次检索词：{previous_query}\n"
                    f"不足原因：{grade.text}\n"
                    f"上次命中资料：\n{hit_text}"
                ),
            )

            generated_query = str(result.get("query") or "")

            return distinct_query(
                generated_query,
                previous_query,
            ) or fallback

        except Exception:
            return fallback