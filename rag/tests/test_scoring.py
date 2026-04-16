"""
评分公式单元测试
"""
from datetime import datetime, timedelta
import pytest
from lib.scoring import (
    compute_composite_score,
    compute_length_score,
    compute_time_score,
    score_formula_str,
)
from lib import config


def test_default_weights_sum():
    """默认权重总和应为 1.0"""
    assert abs(sum(config.WEIGHTS_DEFAULT.values()) - 1.0) < 1e-9


def test_time_sensitive_weights_sum():
    """时效权重总和应为 1.0"""
    assert abs(sum(config.WEIGHTS_TIME_SENSITIVE.values()) - 1.0) < 1e-9


def test_composite_score_range():
    """综合分应在 [0, 1] 范围内（所有分量均在 [0,1]）"""
    s = compute_composite_score(0.8, 0.7, 0.9, 0.5, 0.3, 0.2)
    assert 0.0 <= s <= 1.0


def test_composite_score_time_sensitive():
    """时效模式下，time 分量权重更高，高 time_score 应使总分更高"""
    s_default   = compute_composite_score(0.5, 0.5, 1.0, 0.5, 0.5, 0.5, time_sensitive=False)
    s_sensitive = compute_composite_score(0.5, 0.5, 1.0, 0.5, 0.5, 0.5, time_sensitive=True)
    assert s_sensitive > s_default


def test_composite_score_all_zeros():
    """全零输入应返回 0.0"""
    assert compute_composite_score(0, 0, 0, 0, 0, 0) == 0.0


def test_composite_score_all_ones():
    """全 1 输入应返回 1.0"""
    assert abs(compute_composite_score(1, 1, 1, 1, 1, 1) - 1.0) < 1e-9


def test_length_score_zero():
    assert compute_length_score("") == 0.0


def test_length_score_500_chars():
    assert compute_length_score("a" * 500) == 1.0


def test_length_score_over_500():
    """超过 500 字应截断为 1.0"""
    assert compute_length_score("a" * 1000) == 1.0


def test_length_score_short():
    """100 字应返回 0.2"""
    assert abs(compute_length_score("a" * 100) - 0.2) < 1e-9


def test_time_score_today():
    """今天发布的评论时效分应接近 1.0"""
    s = compute_time_score(datetime.now())
    assert s > 0.99


def test_time_score_180_days():
    """180 天前的评论约为 0.37（exp(-1)）"""
    past = datetime.now() - timedelta(days=180)
    s = compute_time_score(past)
    assert abs(s - 0.3679) < 0.01


def test_time_score_decay():
    """越旧的评论时效分越低"""
    s1 = compute_time_score(datetime.now() - timedelta(days=30))
    s2 = compute_time_score(datetime.now() - timedelta(days=90))
    assert s1 > s2


def test_score_formula_str():
    """公式字符串应包含 '=' 和所有维度名"""
    s = score_formula_str(0.8, 0.7, 0.9, 0.5, 0.3, 0.2)
    for key in ("rerank", "quality", "time", "length"):
        assert key in s
    assert "=" in s
