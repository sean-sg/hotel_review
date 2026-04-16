"""
四路并行召回与 RRF 融合模块

召回路：
  1. vector_recall       评论正文向量召回
  2. bm25_recall         BM25 关键词召回
  3. reverse_query_recall 反向 Query 向量召回
  4. hyde_recall          HyDE 假设文档向量召回

RRF 融合：rrf_fuse
并行入口：parallel_recall
"""
from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from . import config

if TYPE_CHECKING:
    import pandas as pd
    from .bm25 import InvertedIndex
    from .embedding import EmbeddingClient
    from .intent import ExpandedQuery, QueryIntent
    from .vector_store import CommentVectorStore, ReverseQueryVectorStore

logger = logging.getLogger(__name__)


# ── 数据类 ──────────────────────────────────────────────────────────

@dataclass
class RetrievalResult:
    """单路召回的一条结果"""
    comment_id: str
    document:   str
    score:      float
    rank:       int            # 该路内的排名（1-indexed）
    source:     str            # "vector" | "bm25" | "reverse" | "hyde"
    query_idx:  int = 0        # 来自哪条 expanded_query
    metadata:   dict = field(default_factory=dict)


@dataclass
class FusedCandidate:
    """RRF 融合后的候选评论"""
    comment_id:    str
    document:      str
    rrf_score:     float
    route_summary: str         # 来源路由可读摘要
    metadata:      dict = field(default_factory=dict)


# ── 各路召回 ────────────────────────────────────────────────────────

def vector_recall(
    queries:      list["ExpandedQuery"],
    df:           "pd.DataFrame",
    vector_store: "CommentVectorStore",
    intent:       "QueryIntent",
    top_k:        int = 50,
) -> list[RetrievalResult]:
    """
    评论正文向量召回路。

    当意图中含有精确房型时，同时召回：
      - 带房型过滤的结果（top_k 条，确保房型相关性）
      - 不带过滤的结果（top_k//2 条，捕获跨房型的属性描述）
    两路合并去重后按原始得分排名，确保「隔音/位置」等属性词不因房型过滤而丢失。
    """
    from .embedding import EmbeddingClient

    ec = EmbeddingClient()
    results: list[RetrievalResult] = []

    for q_idx, eq in enumerate(queries):
        vec = ec.embed_single(eq.query)

        # 带房型过滤的候选
        hits_filtered = vector_store.query(vec, top_k=top_k, room_type_filter=intent.room_type)

        # 无过滤的补充候选（仅在有房型意图时才补充，避免无意义扩散）
        hits_global: list[dict] = []
        if intent.room_type:
            hits_global = vector_store.query(vec, top_k=top_k // 2, room_type_filter=None)

        # 合并去重：已出现的 comment_id 保留得分较高的那条
        seen: dict[str, dict] = {}
        for h in hits_filtered + hits_global:
            cid = h["comment_id"]
            if cid not in seen or h["score"] > seen[cid]["score"]:
                seen[cid] = h

        # 按得分降序重新排名
        merged = sorted(seen.values(), key=lambda x: x["score"], reverse=True)
        for rank, h in enumerate(merged, 1):
            results.append(RetrievalResult(
                comment_id=h["comment_id"],
                document=h["document"],
                score=h["score"],
                rank=rank,
                source="vector",
                query_idx=q_idx,
                metadata=h.get("metadata", {}),
            ))
    return results


def bm25_recall(
    queries:        list["ExpandedQuery"],
    inverted_index: "InvertedIndex",
    top_k:          int = 50,
) -> list[RetrievalResult]:
    """BM25 关键词召回路（不做房型过滤）"""
    results: list[RetrievalResult] = []

    for q_idx, eq in enumerate(queries):
        hits = inverted_index.search(eq.query, topk=top_k)
        for rank, (doc_id, score) in enumerate(hits, 1):
            doc_text = inverted_index.documents.get(doc_id, "")
            results.append(RetrievalResult(
                comment_id=doc_id,
                document=doc_text,
                score=score,
                rank=rank,
                source="bm25",
                query_idx=q_idx,
            ))
    return results


def reverse_query_recall(
    queries:       list["ExpandedQuery"],
    df:            "pd.DataFrame",
    reverse_store: "ReverseQueryVectorStore",
    intent:        "QueryIntent",
    top_k:         int = 50,
) -> list[RetrievalResult]:
    """反向 Query 向量召回路"""
    from .embedding import EmbeddingClient

    ec = EmbeddingClient()
    # 先收集全部命中，再去重（同一 comment_id 取最高分）
    best: dict[str, tuple[float, str, dict]] = {}  # comment_id -> (score, doc, meta)

    for q_idx, eq in enumerate(queries):
        vec = ec.embed_single(eq.query)
        hits_filtered = reverse_store.query(vec, top_k=top_k, room_type_filter=intent.room_type)
        hits_global: list[dict] = []
        if intent.room_type:
            hits_global = reverse_store.query(vec, top_k=top_k // 2, room_type_filter=None)
        # 合并，同一 comment_id 取最高分
        seen_rq: dict[str, dict] = {}
        for h in hits_filtered + hits_global:
            cid = h["comment_id"]
            if cid not in seen_rq or h["score"] > seen_rq[cid]["score"]:
                seen_rq[cid] = h
        hits = list(seen_rq.values())
        for h in hits:
            cid = h["comment_id"]
            if cid not in best or h["score"] > best[cid][0]:
                best[cid] = (h["score"], h["document"], h.get("metadata", {}))

    # 回查 df 确认评论存在，并获取正文
    results: list[RetrievalResult] = []
    sorted_best = sorted(best.items(), key=lambda x: x[1][0], reverse=True)
    for rank, (cid, (score, doc, meta)) in enumerate(sorted_best[:top_k], 1):
        # 尝试从 df 获取原始评论正文
        try:
            actual_doc = str(df.loc[int(cid), "comment"]) if int(cid) in df.index else doc
        except (KeyError, ValueError):
            actual_doc = doc
        results.append(RetrievalResult(
            comment_id=cid,
            document=actual_doc,
            score=score,
            rank=rank,
            source="reverse",
            metadata=meta,
        ))
    return results


def hyde_recall(
    queries:          list["ExpandedQuery"],
    df:               "pd.DataFrame",
    vector_store:     "CommentVectorStore",
    embedding_client: "EmbeddingClient",
    top_k:            int = 50,
) -> list[RetrievalResult]:
    """
    HyDE（Hypothetical Document Embeddings）召回路。

    对每条 query 生成假设住客评论（≤150字），
    用生成文本的向量检索向量库，不做房型过滤。
    """
    from openai import OpenAI

    # HyDE 始终使用本地 vLLM；未配置时返回空列表
    if not config.VLLM_BASE_URL:
        logger.warning("HyDE：VLLM_BASE_URL 未配置，跳过 HyDE 召回路")
        return []

    llm   = OpenAI(api_key="EMPTY", base_url=config.VLLM_BASE_URL)
    model = config.VLLM_MODEL

    results: list[RetrievalResult] = []

    for q_idx, eq in enumerate(queries):
        try:
            resp = llm.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": config.HYDE_SYSTEM_PROMPT},
                    {"role": "user",   "content": eq.query},
                ],
                temperature=0.7,
                max_tokens=200,
            )
            hypothetical_doc = resp.choices[0].message.content.strip()
        except Exception:
            logger.warning("HyDE 生成失败（query=%r），跳过该路", eq.query, exc_info=True)
            continue

        vec  = embedding_client.embed_single(hypothetical_doc)
        hits = vector_store.query(vec, top_k=top_k, room_type_filter=None)
        for rank, h in enumerate(hits, 1):
            results.append(RetrievalResult(
                comment_id=h["comment_id"],
                document=h["document"],
                score=h["score"],
                rank=rank,
                source="hyde",
                query_idx=q_idx,
                metadata=h.get("metadata", {}),
            ))

    return results


# ── 并行召回入口 ─────────────────────────────────────────────────────

def parallel_recall(
    queries:          list["ExpandedQuery"],
    df:               "pd.DataFrame",
    vector_store:     "CommentVectorStore",
    reverse_store:    "ReverseQueryVectorStore",
    inverted_index:   "InvertedIndex",
    embedding_client: "EmbeddingClient",
    intent:           "QueryIntent",
    enable_hyde:      bool = True,
    top_k:            int = 50,
) -> tuple[dict[str, list[RetrievalResult]], dict[str, float]]:
    """
    使用 ThreadPoolExecutor 并发运行四路召回。

    返回:
      results_by_source  : {"vector": [...], "bm25": [...], "reverse": [...], "hyde": [...]}
      latency_ms_by_source: {"vector": Xms, "bm25": Xms, "reverse": Xms, "hyde": Xms}
    """
    tasks = {
        "vector":  lambda: vector_recall(queries, df, vector_store, intent, top_k),
        "bm25":    lambda: bm25_recall(queries, inverted_index, top_k),
        "reverse": lambda: reverse_query_recall(queries, df, reverse_store, intent, top_k),
    }
    if enable_hyde:
        tasks["hyde"] = lambda: hyde_recall(queries, df, vector_store, embedding_client, top_k)

    results_by_source:   dict[str, list[RetrievalResult]] = {}
    latency_ms_by_source: dict[str, float]               = {}

    def _run(name: str, fn) -> tuple[str, list[RetrievalResult], float]:
        t0 = time.time()
        res = fn()
        elapsed_ms = (time.time() - t0) * 1000
        return name, res, elapsed_ms

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(_run, name, fn): name for name, fn in tasks.items()}
        for future in as_completed(futures):
            name, res, elapsed_ms = future.result()
            results_by_source[name]    = res
            latency_ms_by_source[name] = elapsed_ms

    # HyDE 未启用时填 0
    if not enable_hyde:
        results_by_source["hyde"]    = []
        latency_ms_by_source["hyde"] = 0.0

    return results_by_source, latency_ms_by_source


# ── RRF 融合 ─────────────────────────────────────────────────────────

def rrf_fuse(
    results_by_source: dict[str, list[RetrievalResult]],
    df:                "pd.DataFrame | None" = None,
    k:                 int = 60,
) -> list[FusedCandidate]:
    """
    Reciprocal Rank Fusion：将多路结果按 RRF 公式合并。

    每条结果贡献 1/(k + rank) 到对应评论的 RRF 分。
    返回按 rrf_score 降序排列的 FusedCandidate 列表。
    """
    # {comment_id: {"rrf": float, "doc": str, "routes": list[str], "meta": dict}}
    accumulated: dict[str, dict] = {}

    for source, results in results_by_source.items():
        for r in results:
            cid = r.comment_id
            contrib = 1.0 / (k + r.rank)
            route_tag = f"{source}:第{r.rank}名(Q{r.query_idx})"

            if cid not in accumulated:
                accumulated[cid] = {
                    "rrf":    0.0,
                    "doc":    r.document,
                    "routes": [],
                    "meta":   r.metadata,
                }
            accumulated[cid]["rrf"]    += contrib
            accumulated[cid]["routes"].append(route_tag)

    fused = []
    for cid, data in accumulated.items():
        route_summary = " | ".join(data["routes"])
        fused.append(FusedCandidate(
            comment_id=cid,
            document=data["doc"],
            rrf_score=data["rrf"],
            route_summary=route_summary,
            metadata=data["meta"],
        ))

    fused.sort(key=lambda x: x.rrf_score, reverse=True)
    return fused
