"""
全局配置常量
所有敏感信息（API Key、URL）均从环境变量读取，禁止硬编码
"""
import os

# ── Embedding ──────────────────────────────────────────────
# text-embedding-v4 支持可选维度：128 / 256 / 512 / 1024（默认）
# 维度越小速度越快，精度略降；换维度后须删除 data/ 重建索引
EMBED_MODEL = "text-embedding-v4"
EMBED_DIM   = 512
EMBED_BATCH = 10          # ModelScope 单批最大条数

# ── LLM 模型名 ─────────────────────────────────────────────
INTENT_MODEL = "qwen3-max-2026-01-23"      # 意图检测 + 查询扩展（ModelScope）
RERANK_MODEL = "qwen3-rerank"   # Rerank（ModelScope）
GEN_MODEL    = "qwen3-max-2026-01-23"     # 最终问答生成（ModelScope，流式）

# ── 本地 vLLM 配置（HyDE 专用）────────────────────────────
# HyDE 始终使用本地 vLLM，未配置时跳过 HyDE 召回路
VLLM_BASE_URL = os.getenv("VLLM_BASE_URL", "http://localhost:8000/v1")
VLLM_MODEL    = os.getenv("VLLM_MODEL", "qwen")

# ── DashScope API（Embedding 专用）────────────────────────
DASHSCOPE_API_KEY  = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


# ── BM25 参数 ──────────────────────────────────────────────
BM25_K1 = 1.5
BM25_B  = 0.75

# ── 召回 & 融合参数 ────────────────────────────────────────
TOP_K        = 50   # 每路每条查询返回的候选数
RERANK_TOP_N = 30   # 送入 Rerank 的候选数
RRF_K        = 60   # RRF 公式平滑参数

# ── 综合评分权重 ───────────────────────────────────────────
WEIGHTS_DEFAULT: dict[str, float] = {
    "rerank":       0.40,
    "quality":      0.25,
    "time":         0.20,
    "length":       0.05,
    "review_count": 0.05,
    "useful_count": 0.05,
}

# 时效性激活时（intent.time_sensitivity 非空）使用此权重
WEIGHTS_TIME_SENSITIVE: dict[str, float] = {
    "rerank":       0.30,   # 从 0.40 降低 0.10
    "quality":      0.20,   # 从 0.25 降低 0.05
    "time":         0.35,   # 从 0.20 提升 0.15
    "length":       0.05,
    "review_count": 0.05,
    "useful_count": 0.05,
}

assert abs(sum(WEIGHTS_DEFAULT.values()) - 1.0) < 1e-9, "默认权重之和必须为 1.0"
assert abs(sum(WEIGHTS_TIME_SENSITIVE.values()) - 1.0) < 1e-9, "时效权重之和必须为 1.0"

# ── HyDE 系统提示词 ────────────────────────────────────────
HYDE_SYSTEM_PROMPT = (
    "你是一位上海和平饭店的住客。"
    "请根据用户提问，用第一人称写一段真实的住客评论（150字以内）。"
    "评论应能回答用户的问题，风格自然，内容具体。"
    "只输出评论正文，不要任何前缀、标题或解释。"
)

# ── 存储路径 ───────────────────────────────────────────────
import pathlib
_RAG_DIR    = pathlib.Path(__file__).parent.parent   # rag/
DATA_DIR    = _RAG_DIR / "data"
CHROMA_PATH = str(DATA_DIR / "chroma_db")
BM25_PATH   = str(DATA_DIR / "bm25_index.pkl")
