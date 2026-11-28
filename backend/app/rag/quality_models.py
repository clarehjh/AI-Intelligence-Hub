"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-28 18:04:49
LastEditors: Huangjiahui
LastEditTime: 2026-11-28 18:05:01
"""

from dataclasses import dataclass

#frozen=True 表示创建后不能修改
# HitGrade：一次检索是否相关
# RetrieveEval：检索过程状态
# RetrieveLoopResult：整个检索循环的最终结果
@dataclass(frozen=True)
class HitGrade:
    ok: bool
    reason: str
    text: str


@dataclass(frozen=True)
class RetrieveEval:
    ok: bool
    reason: str
    text: str
    retried: bool
    query: str
    retry_query: str | None = None


@dataclass(frozen=True)
class RetrieveLoopResult:
    hits: list[dict]
    raw_hits: list[dict]
    eval: RetrieveEval
    used_query: str
    retrieve_count: int
