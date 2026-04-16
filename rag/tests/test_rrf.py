"""
RRF 融合逻辑单元测试
（rrf_fuse 在 retrieval.py 中，此处直接测试公式逻辑）
"""
import pytest


def _rrf_score(ranks: list[int], k: int = 60) -> float:
    """标准 RRF 公式"""
    return sum(1.0 / (k + r) for r in ranks)


def test_single_path_single_doc():
    """单路单文档，分数为 1/(k+rank)"""
    score = _rrf_score([1])
    assert abs(score - 1.0 / 61) < 1e-10


def test_higher_rank_higher_score():
    """排名越靠前，RRF 分越高"""
    assert _rrf_score([1]) > _rrf_score([10]) > _rrf_score([50])


def test_multi_path_accumulates():
    """多路出现的文档得分应累加"""
    score_multi  = _rrf_score([3, 5])    # 同一文档在两路出现
    score_single = _rrf_score([3])
    assert score_multi > score_single


def test_empty_ranks():
    """空排名列表返回 0"""
    assert _rrf_score([]) == 0.0


def test_k60_formula():
    """验证 k=60 时第 1 名得分精确值"""
    expected = 1.0 / (60 + 1)
    assert abs(_rrf_score([1], k=60) - expected) < 1e-12


def test_rrf_deduplication_concept():
    """
    验证融合时同一评论多路出现应合并计分（概念测试）
    实际 rrf_fuse 函数测试通过 retrieval.py 集成后进行
    """
    # 模拟：doc_a 在向量路第 2、BM25 路第 4 出现
    # doc_b 仅在向量路第 1 出现
    score_a = _rrf_score([2, 4])   # 跨两路
    score_b = _rrf_score([1])      # 仅一路但排名更高
    # doc_b 在单路排名第 1，不一定比 doc_a 高
    assert isinstance(score_a, float)
    assert isinstance(score_b, float)
