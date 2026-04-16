"""
intent.py 优雅降级单元测试（FR-012）
mock LLM 返回非法 JSON，验证不抛异常且返回安全默认值
"""
from unittest.mock import MagicMock, patch
import pytest


def _make_mock_response(content: str):
    """构造 openai ChatCompletion 风格的 mock 响应"""
    msg  = MagicMock()
    msg.content = content
    choice = MagicMock()
    choice.message = msg
    resp = MagicMock()
    resp.choices = [choice]
    return resp


@patch("lib.intent._llm_client")
def test_fallback_on_invalid_json(mock_client, tmp_path):
    """LLM 返回非法 JSON 时，应返回全空意图 + 原始查询"""
    mock_client.chat.completions.create.return_value = _make_mock_response(
        "这不是 JSON 内容"
    )

    from lib.intent import detect_intent_and_expand
    question = "费尔蒙大床房的隔音怎么样"
    result   = detect_intent_and_expand(question)

    assert result.room_type        is None
    assert result.fuzzy_room_type  is None
    assert result.time_sensitivity is None
    assert len(result.expanded_queries) == 1
    assert result.expanded_queries[0].query  == question
    assert abs(result.expanded_queries[0].weight - 1.0) < 1e-9


@patch("lib.intent._llm_client")
def test_fallback_on_missing_fields(mock_client):
    """LLM 返回缺字段的 JSON 也应安全降级"""
    mock_client.chat.completions.create.return_value = _make_mock_response(
        '{"intent": {}}'   # 缺少 expanded_queries
    )

    from lib.intent import detect_intent_and_expand
    question = "酒店早餐怎么样"
    result   = detect_intent_and_expand(question)

    # 至少有一条扩展查询（原始查询本身）
    assert len(result.expanded_queries) >= 1


@patch("lib.intent._llm_client")
def test_no_exception_on_api_error(mock_client):
    """LLM 抛出异常时，不应向上传播"""
    mock_client.chat.completions.create.side_effect = Exception("网络超时")

    from lib.intent import detect_intent_and_expand
    result = detect_intent_and_expand("任意问题")   # 不应 raise

    assert result is not None
    assert result.room_type is None
