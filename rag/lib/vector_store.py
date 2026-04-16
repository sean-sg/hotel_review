"""
ChromaDB 向量库封装

包含两个 collection：
- comment_db       评论正文向量（用于向量召回路）
- reverse_query_db 反向 Query 向量（用于反向 Query 召回路）

两个类共用同一个 PersistentClient（rag/data/chroma_db/）。
build() 方法若 collection 已有足够记录则跳过，支持断点续建。
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import chromadb
from chromadb.config import Settings

from . import config

if TYPE_CHECKING:
    import pandas as pd
    from .embedding import EmbeddingClient

logger = logging.getLogger(__name__)


def _get_client() -> chromadb.PersistentClient:
    """获取（或创建）本地持久化 ChromaDB 客户端"""
    return chromadb.PersistentClient(
        path=config.CHROMA_PATH,
        settings=Settings(anonymized_telemetry=False),
    )


class CommentVectorStore:
    """
    评论正文向量库

    collection 名: comment_db
    距离函数: cosine（余弦相似度）
    metadata keys: comment_id, room_type, publish_date, score
    """

    COLLECTION_NAME = "comment_db"

    def __init__(self) -> None:
        self._client = _get_client()
        self._col = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    # ── 只读属性 ────────────────────────────────────────────────────

    def count(self) -> int:
        return self._col.count()

    # ── 构建 ────────────────────────────────────────────────────────

    def build(
        self,
        df: "pd.DataFrame",
        embedding_client: "EmbeddingClient",
        batch_size: int = 10,
    ) -> None:
        """
        将 DataFrame 中每条评论写入向量库。

        df 须含列: comment, room_type, publish_date, score_num, quality_score
        行索引作为 comment_id。

        若已有记录数 == len(df)，则跳过（断点续建）。
        """
        expected = len(df)
        existing = self.count()
        if existing >= expected:
            logger.info("comment_db 已存在 %d 条，跳过构建", existing)
            return

        logger.info("开始构建 comment_db，共 %d 条…", expected)
        rows = df.reset_index(drop=False)  # 保留原始索引为列

        # 兼容 index 作为 comment_id
        if "index" in rows.columns:
            rows = rows.rename(columns={"index": "comment_id"})
        else:
            rows["comment_id"] = rows.index.astype(str)

        texts     = rows["comment"].astype(str).tolist()
        ids       = rows["comment_id"].astype(str).tolist()
        metadatas = [
            {
                "comment_id":   str(row["comment_id"]),
                "room_type":    str(row.get("room_type", "") or ""),
                "publish_date": str(row.get("publish_date", "") or ""),
                "score":        float(row.get("score_num", 0) or 0),
                "quality_score": float(row.get("quality_score", 0) or 0),
            }
            for _, row in rows.iterrows()
        ]

        # 分批 embed + upsert
        for start in range(0, len(texts), batch_size):
            batch_texts = texts[start : start + batch_size]
            batch_ids   = ids[start : start + batch_size]
            batch_meta  = metadatas[start : start + batch_size]

            vecs = embedding_client.embed_batch(batch_texts)
            self._col.upsert(
                ids=batch_ids,
                embeddings=vecs,
                documents=batch_texts,
                metadatas=batch_meta,
            )
            logger.debug("comment_db upsert %d/%d", min(start + batch_size, len(texts)), len(texts))

        logger.info("comment_db 构建完成，共 %d 条", self.count())

    # ── 查询 ────────────────────────────────────────────────────────

    def query(
        self,
        query_vec: list[float],
        top_k: int = 50,
        room_type_filter: str | None = None,
    ) -> list[dict]:
        """
        近似最近邻检索。

        返回 list[dict]，每条包含:
          comment_id, document, distance, metadata
        """
        where = {"room_type": room_type_filter} if room_type_filter else None

        result = self._col.query(
            query_embeddings=[query_vec],
            n_results=min(top_k, max(self.count(), 1)),
            where=where,
            include=["documents", "distances", "metadatas"],
        )

        hits = []
        for doc, dist, meta in zip(
            result["documents"][0],
            result["distances"][0],
            result["metadatas"][0],
        ):
            hits.append({
                "comment_id": meta.get("comment_id", ""),
                "document":   doc,
                "distance":   dist,
                "score":      1 - dist,  # cosine similarity
                "metadata":   meta,
            })
        return hits


class ReverseQueryVectorStore:
    """
    反向 Query 向量库

    collection 名: reverse_query_db
    每条记录对应一条评论的某一个反向 Query（id: {comment_id}_q{i}）
    metadata keys: comment_id, room_type, query_index
    """

    COLLECTION_NAME = "reverse_query_db"

    def __init__(self) -> None:
        self._client = _get_client()
        self._col = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    # ── 只读属性 ────────────────────────────────────────────────────

    def count(self) -> int:
        return self._col.count()

    # ── 构建 ────────────────────────────────────────────────────────

    def build(
        self,
        rows: list[dict],
        embedding_client: "EmbeddingClient",
        batch_size: int = 10,
    ) -> None:
        """
        写入展开后的 (id, query_text, comment_id, room_type) 记录列表。

        每条 rows 元素须含:
          id, text, comment_id, room_type

        若已有记录数 == len(rows)，则跳过。
        """
        expected = len(rows)
        existing = self.count()
        if existing >= expected:
            logger.info("reverse_query_db 已存在 %d 条，跳过构建", existing)
            return

        logger.info("开始构建 reverse_query_db，共 %d 条…", expected)

        texts     = [r["text"]       for r in rows]
        ids       = [r["id"]         for r in rows]
        metadatas = [
            {
                "comment_id":  str(r["comment_id"]),
                "room_type":   str(r.get("room_type", "") or ""),
                "query_index": int(r.get("query_index", 0)),
            }
            for r in rows
        ]

        for start in range(0, len(texts), batch_size):
            batch_texts = texts[start : start + batch_size]
            batch_ids   = ids[start : start + batch_size]
            batch_meta  = metadatas[start : start + batch_size]

            vecs = embedding_client.embed_batch(batch_texts)
            self._col.upsert(
                ids=batch_ids,
                embeddings=vecs,
                documents=batch_texts,
                metadatas=batch_meta,
            )
            logger.debug("reverse_query_db upsert %d/%d", min(start + batch_size, len(texts)), len(texts))

        logger.info("reverse_query_db 构建完成，共 %d 条", self.count())

    # ── 查询 ────────────────────────────────────────────────────────

    def query(
        self,
        query_vec: list[float],
        top_k: int = 50,
        room_type_filter: str | None = None,
    ) -> list[dict]:
        """
        检索反向 Query 向量，返回对应评论信息。

        返回 list[dict]，每条包含:
          comment_id, document, distance, score, metadata
        """
        where = {"room_type": room_type_filter} if room_type_filter else None

        result = self._col.query(
            query_embeddings=[query_vec],
            n_results=min(top_k, max(self.count(), 1)),
            where=where,
            include=["documents", "distances", "metadatas"],
        )

        hits = []
        for doc, dist, meta in zip(
            result["documents"][0],
            result["distances"][0],
            result["metadatas"][0],
        ):
            hits.append({
                "comment_id": meta.get("comment_id", ""),
                "document":   doc,
                "distance":   dist,
                "score":      1 - dist,
                "metadata":   meta,
            })
        return hits
