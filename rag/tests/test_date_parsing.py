"""
中文日期解析单元测试
"""
from datetime import datetime
import pytest
from lib.scoring import parse_chinese_date


def test_normal_format():
    """标准格式「2025年3月28日」"""
    dt = parse_chinese_date("2025年3月28日")
    assert dt == datetime(2025, 3, 28)


def test_single_digit_month_day():
    """单位数月日「2024年1月5日」"""
    dt = parse_chinese_date("2024年1月5日")
    assert dt == datetime(2024, 1, 5)


def test_with_extra_text():
    """日期嵌在其他文字中"""
    dt = parse_chinese_date("入住时间：2025年11月20日，非常满意")
    assert dt == datetime(2025, 11, 20)


def test_missing_month_day():
    """缺少月日应返回 None"""
    assert parse_chinese_date("2025年") is None


def test_non_chinese_format():
    """英文格式日期应返回 None"""
    assert parse_chinese_date("2025-03-28") is None


def test_empty_string():
    """空字符串应返回 None"""
    assert parse_chinese_date("") is None


def test_none_input():
    """None 输入应返回 None"""
    assert parse_chinese_date(None) is None


def test_invalid_date():
    """无效日期（13月）应返回 None"""
    assert parse_chinese_date("2025年13月1日") is None


def test_december():
    """12月正常解析"""
    dt = parse_chinese_date("2023年12月31日")
    assert dt == datetime(2023, 12, 31)
