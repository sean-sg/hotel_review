"""
流式回答生成模块

使用 qwen-plus（DashScope）根据精排后的 Top-K 评论流式生成回答。
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Iterator

from openai import OpenAI

from . import config

if TYPE_CHECKING:
    from .rerank import RankedCandidate
    from .scoring import compute_composite_score

logger = logging.getLogger(__name__)

# ── 模块级客户端 ─────────────────────────────────────────────────────
_gen_client = OpenAI(
    api_key=config.DASHSCOPE_API_KEY or "placeholder",
    base_url=config.DASHSCOPE_BASE_URL,
)

_SYSTEM_PROMPT = """你是上海和平饭店的智能客服助手，专门基于真实住客评论回答用户问题。

回答要求：
1. 仅依据提供的评论内容作答，不要编造信息
2. 如果评论内容不足以回答问题，坦诚告知
3. 回答简洁清晰，突出最有价值的信息
4. 适当引用具体评论细节增加可信度
5. 使用简体中文，语气亲切专业
"""


def build_context(candidates: list["RankedCandidate"], max_chars: int = 3000) -> str:
    """
    将精排后的候选评论拼接为 Context 字符串，控制总长度。
    """
    parts = []
    total = 0
    for i, c in enumerate(candidates, 1):
        snippet = f"[评论{i}] {c.document}"
        if total + len(snippet) > max_chars:
            break
        parts.append(snippet)
        total += len(snippet)
    return "\n\n".join(parts)


def stream_answer(
    question:   str,
    candidates: list["RankedCandidate"],
    top_k:      int = 10,
) -> Iterator[str]:
    """
    流式生成回答，yield 逐个文本片段。

    用法:
        for chunk in stream_answer(question, ranked_candidates):
            print(chunk, end="", flush=True)
    """
    context = build_context(candidates[:top_k])
    user_message = f"以下是来自住客的评论：\n\n{context}\n\n用户问题：{question}"

    try:
        stream = _gen_client.chat.completions.create(
            model=config.GEN_MODEL,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user",   "content": user_message},
            ],
            temperature=0.3,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content
    except Exception:
        logger.error("流式生成失败", exc_info=True)
        yield "⚠️ 生成回答时出现错误，请稍后重试。"
