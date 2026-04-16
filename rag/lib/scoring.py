"""
评分计算模块
- 中文日期解析
- 时效性得分（指数衰减）
- 综合评分公式
"""
import re
import math
from datetime import datetime, date
from . import config


def parse_chinese_date(date_str: str) -> datetime | None:
    """
    解析中文格式日期，如「2025年3月28日」→ datetime(2025, 3, 28)
    无法解析时返回 None
    """
    if not date_str or not isinstance(date_str, str):
        return None

    m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", date_str)
    if not m:
        return None

    try:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def compute_time_score(publish_date: datetime, today: datetime | None = None) -> float:
    """
    时效性得分，指数衰减，半衰期约 180 天
    publish_date 距今越近，得分越高（最高 1.0）
    """
    if today is None:
        today = datetime.now()

    days_ago = max((today - publish_date).days, 0)
    return math.exp(-days_ago / 180)


def compute_length_score(text: str) -> float:
    """
    评论长度得分，500 字封顶
    """
    if not text:
        return 0.0
    return min(len(text) / 500, 1.0)


def normalize_score(value: float, max_val: float) -> float:
    """将 [0, max_val] 线性归一化到 [0, 1]"""
    if max_val <= 0:
        return 0.0
    return min(max(value, 0.0), max_val) / max_val


def compute_composite_score(
    rerank_score:       float,
    quality_score:      float,
    time_score:         float,
    length_score:       float,
    review_count_score: float,
    useful_count_score: float,
    time_sensitive:     bool = False,
) -> float:
    """
    综合评分，根据 time_sensitive 选择对应权重字典
    所有输入分值应在 [0, 1] 范围内
    """
    w = config.WEIGHTS_TIME_SENSITIVE if time_sensitive else config.WEIGHTS_DEFAULT

    return (
        w["rerank"]       * rerank_score       +
        w["quality"]      * quality_score       +
        w["time"]         * time_score          +
        w["length"]       * length_score        +
        w["review_count"] * review_count_score  +
        w["useful_count"] * useful_count_score
    )


def score_formula_str(
    rerank_score:       float,
    quality_score:      float,
    time_score:         float,
    length_score:       float,
    review_count_score: float,
    useful_count_score: float,
    time_sensitive:     bool = False,
) -> str:
    """返回评分公式的可读字符串，用于 Notebook 展示"""
    w = config.WEIGHTS_TIME_SENSITIVE if time_sensitive else config.WEIGHTS_DEFAULT
    total = compute_composite_score(
        rerank_score, quality_score, time_score,
        length_score, review_count_score, useful_count_score,
        time_sensitive,
    )
    parts = [
        f"rerank×{w['rerank']}={w['rerank']*rerank_score:.3f}",
        f"quality×{w['quality']}={w['quality']*quality_score:.3f}",
        f"time×{w['time']}={w['time']*time_score:.3f}",
        f"length×{w['length']}={w['length']*length_score:.3f}",
        f"reviews×{w['review_count']}={w['review_count']*review_count_score:.3f}",
        f"useful×{w['useful_count']}={w['useful_count']*useful_count_score:.3f}",
    ]
    return " + ".join(parts) + f" = {total:.4f}"
