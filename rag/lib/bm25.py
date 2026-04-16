"""
BM25 倒排索引
移植自参考实现（RAG_reference/酒店评论知识库构建.ipynb），
使用 jieba 分词 + 自实现 BM25 公式（k1=1.5, b=0.75）
"""
import re
import math
import pickle
from collections import Counter
from pathlib import Path

import jieba
import nltk
from tqdm.notebook import tqdm as tqdm_notebook
from tqdm import tqdm as tqdm_terminal


class InvertedIndex:
    """基于 BM25 的倒排索引"""

    def __init__(
        self,
        k1: float = 1.5,
        b:  float = 0.75,
        stopwords_file: str | None = None,
    ):
        self.k1 = k1
        self.b  = b

        self.index:          dict[str, dict[str, int]] = {}   # {词项: {doc_id: 词频}}
        self.doc_lengths:    dict[str, int]             = {}   # {doc_id: 文档词数}
        self.documents:      dict[str, str]             = {}   # {doc_id: 原文}
        self.avg_doc_length: float                      = 0.0
        self.num_docs:       int                        = 0

        # 加载停用词
        self.stopwords: set[str] = set()
        if stopwords_file and Path(stopwords_file).exists():
            with open(stopwords_file, encoding="utf-8") as f:
                self.stopwords.update(line.strip() for line in f)
        try:
            nltk.data.find("corpora/stopwords")
        except LookupError:
            nltk.download("stopwords", quiet=True)
        try:
            from nltk.corpus import stopwords as nltk_sw
            self.stopwords.update(nltk_sw.words("english"))
        except Exception:
            pass

        jieba.initialize()

    # ── 分词 ────────────────────────────────────────────────

    def tokenize(self, text: str) -> list[str]:
        """jieba 分词 + 停用词过滤 + 非中英文字符去除"""
        text = re.sub(r"\s+", "", text)
        tokens = jieba.lcut(text)

        pat = re.compile(r"[^\u4e00-\u9fffa-zA-Z]")
        return [
            t.lower()
            for t in tokens
            if t.lower() not in self.stopwords and not pat.search(t)
        ]

    # ── 构建 ────────────────────────────────────────────────

    def build(self, documents: dict[str, str], notebook: bool = False) -> None:
        """
        构建倒排索引
        documents: {doc_id: 评论文本}
        notebook:  True 时使用 tqdm_notebook 显示进度条
        """
        self.documents = documents
        self.num_docs  = len(documents)

        _tqdm = tqdm_notebook if notebook else tqdm_terminal
        total_len = 0

        for doc_id, text in _tqdm(documents.items(), desc="分词与构建索引"):
            tokens    = self.tokenize(text)
            doc_len   = len(tokens)
            self.doc_lengths[doc_id] = doc_len
            total_len += doc_len

            for term, freq in Counter(tokens).items():
                if term not in self.index:
                    self.index[term] = {}
                self.index[term][doc_id] = freq

        self.avg_doc_length = total_len / self.num_docs if self.num_docs else 0.0
        print(
            f"倒排索引构建完成: {len(self.index)} 个词项, "
            f"{self.num_docs} 篇文档, "
            f"平均长度 {self.avg_doc_length:.1f} 词"
        )

    # ── 检索 ────────────────────────────────────────────────

    def search(self, query: str, topk: int = 10) -> list[tuple[str, float]]:
        """
        BM25 检索
        返回: [(doc_id, bm25_score), ...] 按分数降序
        """
        query_tokens = self.tokenize(query)
        if not query_tokens:
            return []

        # 计算每个查询词的 IDF
        idf: dict[str, float] = {}
        for term in query_tokens:
            if term in self.index:
                df = len(self.index[term])
                idf[term] = math.log((self.num_docs - df + 0.5) / (df + 0.5) + 1.0)

        # 计算文档 BM25 分数
        scores: dict[str, float] = {}
        for term in query_tokens:
            if term not in self.index:
                continue
            for doc_id, tf in self.index[term].items():
                doc_len     = self.doc_lengths[doc_id]
                norm_factor = 1 - self.b + self.b * (doc_len / self.avg_doc_length)
                term_score  = idf[term] * (tf * (self.k1 + 1)) / (tf + self.k1 * norm_factor)
                scores[doc_id] = scores.get(doc_id, 0.0) + term_score

        return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:topk]

    # ── 持久化 ──────────────────────────────────────────────

    def save(self, filepath: str) -> None:
        """序列化索引到 pickle 文件"""
        with open(filepath, "wb") as f:
            pickle.dump(
                {
                    "index":          self.index,
                    "doc_lengths":    self.doc_lengths,
                    "avg_doc_length": self.avg_doc_length,
                    "num_docs":       self.num_docs,
                    "documents":      self.documents,
                    "k1":             self.k1,
                    "b":              self.b,
                    "stopwords":      self.stopwords,
                },
                f,
            )
        print(f"倒排索引已保存: {filepath}")

    def load(self, filepath: str) -> None:
        """从 pickle 文件加载索引"""
        with open(filepath, "rb") as f:
            data = pickle.load(f)
        self.index          = data["index"]
        self.doc_lengths    = data["doc_lengths"]
        self.avg_doc_length = data["avg_doc_length"]
        self.num_docs       = data["num_docs"]
        self.documents      = data["documents"]
        self.k1             = data["k1"]
        self.b              = data["b"]
        self.stopwords      = data.get("stopwords", set())
        print(
            f"倒排索引已加载: {len(self.index)} 个词项, "
            f"{self.num_docs} 篇文档"
        )
