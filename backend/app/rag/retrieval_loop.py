from collections.abc import Callable

from app.rag.quality_models import (
    HitGrade,
    RetrieveEval,
    RetrieveLoopResult,
)


def to_eval(
    grade: HitGrade,
    query: str,
    retried: bool,
    retry_query: str | None = None,
) -> RetrieveEval:
    if grade.reason == "relevant":
        return RetrieveEval(
            ok=True,
            reason="retried_ok" if retried else "ok",
            text=grade.text,
            retried=retried,
            query=query,
            retry_query=retry_query,
        )

    if grade.reason == "empty":
        return RetrieveEval(
            ok=False,
            reason="retried_empty" if retried else "empty",
            text="改写后仍无结果" if retried else grade.text,
            retried=retried,
            query=query,
            retry_query=retry_query,
        )

    return RetrieveEval(
        ok=False,
        reason="retried_irrelevant" if retried else "irrelevant",
        text=f"改写后仍不切题：{grade.text}" if retried else grade.text,
        retried=retried,
        query=query,
        retry_query=retry_query,
    )

#retrieve: Callable[[str], list[dict]]
# 意思是：`retrieve` 参数必须是一个函数，这个函数：
# - 接收一个 str
# - 返回 list[dict]
# *：后面的参数必须使用参数名
"""to_eval()：把内部结果转换成统一状态
例如：
relevant     → ok
empty        → empty
irrelevant   → irrelevant
第二次检索时会转换成：
relevant     → retried_ok
empty        → retried_empty
irrelevant   → retried_irrelevant"""
def retrieve_until_relevant(
    *,
    question: str,
    query: str,
    retrieve: Callable[[str], list[dict]],
    grade_hits: Callable[[str, list[dict]], HitGrade],
    rewrite_query: Callable[
        [str, str, HitGrade, list[dict]],
        str,
    ],
) -> RetrieveLoopResult:
    """
    检索一次并评估。
    不足时改写后最多再检索一次。
    """

    first_query = query.strip() or question

    try:
        first_hits = retrieve(first_query)
        first_grade = grade_hits(question, first_hits)
        first_eval = to_eval(
            grade=first_grade,
            query=first_query,
            retried=False,
        )
    except Exception as exc:
        return RetrieveLoopResult(
            hits=[],
            raw_hits=[],
            eval=RetrieveEval(
                ok=False,
                reason="error",
                text=f"检索失败：{exc}",
                retried=False,
                query=first_query,
            ),
            used_query=first_query,
            retrieve_count=1,
        )

    if first_eval.ok:
        return RetrieveLoopResult(
            hits=first_hits,
            raw_hits=first_hits,
            eval=first_eval,
            used_query=first_query,
            retrieve_count=1,
        )

    retry_query = rewrite_query(
        question,
        first_query,
        first_grade,
        first_hits,
    )

    if not retry_query:
        return RetrieveLoopResult(
            hits=[],
            raw_hits=first_hits,
            eval=first_eval,
            used_query=first_query,
            retrieve_count=1,
        )

    try:
        second_hits = retrieve(retry_query)
        second_grade = grade_hits(question, second_hits)
        second_eval = to_eval(
            grade=second_grade,
            query=first_query,
            retried=True,
            retry_query=retry_query,
        )
    except Exception as exc:
        return RetrieveLoopResult(
            hits=[],
            raw_hits=[],
            eval=RetrieveEval(
                ok=False,
                reason="error",
                text=f"改写后再次检索失败：{exc}",
                retried=True,
                query=first_query,
                retry_query=retry_query,
            ),
            used_query=retry_query,
            retrieve_count=2,
        )

    return RetrieveLoopResult(
        hits=second_hits if second_eval.ok else [],
        raw_hits=second_hits,
        eval=second_eval,
        used_query=retry_query,
        retrieve_count=2,
    )