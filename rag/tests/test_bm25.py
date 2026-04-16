"""
InvertedIndex 单元测试
"""
import os
import tempfile
import pytest
from lib.bm25 import InvertedIndex


@pytest.fixture()
def small_index() -> InvertedIndex:
    """构建包含 5 条短文档的小索引"""
    idx = InvertedIndex(k1=1.5, b=0.75)
    docs = {
        "d1": "酒店位置非常好，交通便利，靠近外滩",
        "d2": "早餐非常丰盛，品种多样，服务周到",
        "d3": "房间隔音效果好，睡眠质量很高",
        "d4": "游泳池设施完善，健身房设备齐全",
        "d5": "位置绝佳，性价比高，下次还会再来",
    }
    idx.build(docs)
    return idx


def test_build_basic(small_index):
    """构建后词项数和文档数应大于 0"""
    assert small_index.num_docs == 5
    assert len(small_index.index) > 0
    assert small_index.avg_doc_length > 0


def test_search_returns_results(small_index):
    """关键词检索应返回至少 1 条结果"""
    results = small_index.search("酒店位置")
    assert len(results) > 0


def test_search_ranking(small_index):
    """「位置」查询，d1/d5 应排在结果前列"""
    results = small_index.search("位置交通")
    top_ids = [r[0] for r in results[:3]]
    assert "d1" in top_ids or "d5" in top_ids


def test_search_empty_query(small_index):
    """空查询应返回空列表，不抛异常"""
    assert small_index.search("") == []


def test_search_unknown_term(small_index):
    """完全陌生的词应返回空列表"""
    assert small_index.search("xyzxyz不存在") == []


def test_search_topk(small_index):
    """topk 参数生效"""
    results = small_index.search("酒店", topk=2)
    assert len(results) <= 2


def test_scores_sorted_descending(small_index):
    """返回结果按分数降序"""
    results = small_index.search("房间隔音")
    scores = [s for _, s in results]
    assert scores == sorted(scores, reverse=True)


def test_save_load_roundtrip(small_index):
    """save → load 后检索结果一致"""
    with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as f:
        path = f.name
    try:
        small_index.save(path)
        loaded = InvertedIndex()
        loaded.load(path)

        orig   = small_index.search("位置交通", topk=3)
        loaded_r = loaded.search("位置交通", topk=3)
        assert [r[0] for r in orig] == [r[0] for r in loaded_r]
    finally:
        os.unlink(path)


def test_tokenize_filters_punctuation(small_index):
    """分词结果不包含标点或纯数字"""
    tokens = small_index.tokenize("酒店123！@#位置好")
    for t in tokens:
        assert t.isalpha() or all("\u4e00" <= c <= "\u9fff" for c in t)
