"""
Rerank 精排模块

调用 DashScope TextReRank 原生 SDK 对候选评论精排，
返回带 rerank_score 的有序列表。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

import dashscope
from dashscope import TextReRank

from . import config

if TYPE_CHECKING:
    from .retrieval import FusedCandidate

logger = logging.getLogger(__name__)


@dataclass
class RankedCandidate:
    """精排后的候选评论，含 rerank_score"""
    comment_id:    str
    document:      str
    rerank_score:  float
    rrf_score:     float
    route_summary: str
    metadata:      dict


def rerank_candidates(
    query:      str,
    candidates: list["FusedCandidate"],
    top_n:      int = 30,
) -> list[RankedCandidate]:
    """
    使用 DashScope TextReRank 对候选评论精排。

    参数:
      query      : 用户原始问题
      candidates : RRF 融合后的候选列表（取前 top_n）
      top_n      : 送入 Rerank 的最大条数

    返回按 rerank_score 降序排列的 RankedCandidate 列表。
    """
    to_rank = candidates[:top_n]
    if not to_rank:
        return []

    dashscope.api_key = config.DASHSCOPE_API_KEY
    documents = [c.document for c in to_rank]

    response = TextReRank.call(
        model=config.RERANK_MODEL,
        query=query,
        documents=documents,
        top_n=len(documents),
        return_documents=False,
    )

    if response.status_code != 200:
        raise RuntimeError(f"Rerank 调用失败: {response.message}")

    # {原始 index -> relevance_score}
    score_map: dict[int, float] = {
        r["index"]: r["relevance_score"]
        for r in response.output.results
    }

    ranked = [
        RankedCandidate(
            comment_id    = cand.comment_id,
            document      = cand.document,
            rerank_score  = score_map.get(idx, 0.0),
            rrf_score     = cand.rrf_score,
            route_summary = cand.route_summary,
            metadata      = cand.metadata,
        )
        for idx, cand in enumerate(to_rank)
    ]

    ranked.sort(key=lambda x: x.rerank_score, reverse=True)
    return ranked
