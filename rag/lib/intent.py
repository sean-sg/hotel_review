"""
意图检测与查询扩展模块

使用 qwen-turbo（DashScope）单次调用：
- 提取精确/模糊房型、时效性
- 生成带权重的扩展查询列表

JSON 解析失败时优雅降级：返回全空意图 + 原始查询，不抛异常
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Optional

from openai import OpenAI

from . import config

logger = logging.getLogger(__name__)

# ── 已知房型列表（供 Prompt 使用）────────────────────────────────────
KNOWN_ROOM_TYPES = [
    "费尔蒙大床房",
    "费尔蒙双床房",
    "费尔蒙金尊大床房",
    "和平大床房",
    "和平双床房",
]

# ── 模块级 LLM 客户端（单元测试中被 mock 替换）────────────────────────
_llm_client = OpenAI(
    api_key=config.DASHSCOPE_API_KEY or "placeholder",
    base_url=config.DASHSCOPE_BASE_URL,
)

# ── 数据类 ──────────────────────────────────────────────────────────

@dataclass
class ExpandedQuery:
    query:  str
    weight: float = 1.0


@dataclass
class QueryIntent:
    room_type:        Optional[str]         = None
    fuzzy_room_type:  Optional[str]         = None
    time_sensitivity: Optional[str]         = None
    expanded_queries: list[ExpandedQuery]   = field(default_factory=list)


# ── 内部帮助函数 ────────────────────────────────────────────────────

_SYSTEM_PROMPT = f"""你是一个酒店评论智能问答系统的意图分析器。
根据用户问题，返回严格的 JSON 对象（不要任何额外文本），字段如下：
{{
  "room_type":        "精确房型名称（仅从以下列表中选取，无则填 null）",
  "fuzzy_room_type":  "模糊大类，如「费尔蒙房型」「和平房型」，无则填 null",
  "time_sensitivity": "recent（近期）| past（过去特定时段）| null",
  "expanded_queries": [
    {{"query": "扩展后的查询文本", "weight": 0~1 之间的浮点数}}
  ]
}}

已知房型列表（精确匹配用）：
{', '.join(KNOWN_ROOM_TYPES)}

注意：
1. expanded_queries 第一条必须是原始问题本身（weight 最高）
2. 最多扩展 3 条
3. 所有 weight 之和应为 1.0
4. 只返回 JSON，不要任何前缀或解释
"""


def _safe_parse(raw: str, original_question: str) -> QueryIntent:
    """
    解析 LLM 返回的 JSON 字符串。
    任何解析错误均安全降级：返回全空意图 + 原始查询（weight=1.0）。
    """
    fallback = QueryIntent(
        expanded_queries=[ExpandedQuery(query=original_question, weight=1.0)]
    )

    if not raw or not isinstance(raw, str):
        return fallback

    # 尝试提取 JSON 块（LLM 有时会带 ```json ... ``` 包裹）
    stripped = raw.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        stripped = "\n".join(
            line for line in lines
            if not line.startswith("```")
        ).strip()

    try:
        data = json.loads(stripped)
    except json.JSONDecodeError:
        logger.warning("意图 LLM 返回非法 JSON，已降级: %r", raw[:120])
        return fallback

    if not isinstance(data, dict):
        return fallback

    # 提取 expanded_queries
    raw_queries = data.get("expanded_queries")
    expanded: list[ExpandedQuery] = []
    if isinstance(raw_queries, list):
        for item in raw_queries:
            if isinstance(item, dict):
                q = item.get("query")
                w = item.get("weight")
                if q and isinstance(q, str) and isinstance(w, (int, float)):
                    expanded.append(ExpandedQuery(query=q, weight=float(w)))

    # 降级保底：如果 expanded_queries 缺失/空，补入原始问题
    if not expanded:
        expanded = [ExpandedQuery(query=original_question, weight=1.0)]

    return QueryIntent(
        room_type        = data.get("room_type") or None,
        fuzzy_room_type  = data.get("fuzzy_room_type") or None,
        time_sensitivity = data.get("time_sensitivity") or None,
        expanded_queries = expanded,
    )


# ── 公开接口 ────────────────────────────────────────────────────────

def detect_intent_and_expand(question: str) -> QueryIntent:
    """
    检测用户问题的意图并生成带权重的扩展查询列表。

    失败时（网络异常、非法 JSON 等）优雅降级，不向上抛异常。
    """
    fallback = QueryIntent(
        expanded_queries=[ExpandedQuery(query=question, weight=1.0)]
    )

    try:
        resp = _llm_client.chat.completions.create(
            model=config.INTENT_MODEL,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user",   "content": question},
            ],
            temperature=0.0,
        )
        raw_content = resp.choices[0].message.content
        return _safe_parse(raw_content, question)
    except Exception:
        logger.warning("意图检测调用失败，已降级", exc_info=True)
        return fallback
