# 数据模型: 酒店评论智能问答系统

**功能分支**: `003-rag-qa-system`  
**生成日期**: 2026-04-15

---

## 核心数据实体

### 1. 评论（Comment）

**来源**: `public/enriched_comments.csv`，筛选条件 `keep_for_analysis=True`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | str | 评论唯一 ID（DataFrame index） |
| `comment` | str | 评论正文（向量检索文本 + BM25 文本） |
| `rating` | float | 评分（1-10） |
| `publish_date` | str | 中文格式日期，如「2025年3月28日」，需解析 |
| `room_type` | str | 精确房型，如「费尔蒙大床房」 |
| `fuzzy_room_type` | str | 模糊房型大类，如「大床房」 |
| `quality_score` | float | 预计算质量分（0-1） |
| `useful_count` | int | 点赞数 |
| `review_count` | int | 该评论者历史评论数 |
| `reverse_queries` | list[str] | JSON 数组，2-3条预生成反向 Query |
| `category_summaries` | dict | JSON，分类摘要（生成阶段使用） |
| `keep_for_analysis` | bool | 质量过滤标志 |

**衍生字段**（运行时计算，不持久化）:

| 字段 | 类型 | 说明 |
|------|------|------|
| `publish_date_parsed` | datetime | 解析后的日期对象 |
| `days_ago` | int | 距今天数 |
| `time_score` | float | 时效性得分，`exp(-days_ago / 180)` |
| `length_score` | float | 评论长度得分，`min(len(comment) / 500, 1.0)` |

---

### 2. 查询意图（QueryIntent）

**产生时机**: 每次问答时，由意图检测模块从用户查询提取

```python
@dataclass
class QueryIntent:
    room_type: str | None          # 精确房型，如 "费尔蒙大床房"，无则 None
    fuzzy_room_type: str | None    # 模糊大类，如 "大床房"，无则 None
    time_sensitivity: str | None   # "recent" | "specific_year:2025" | None
    expanded_queries: list[ExpandedQuery]  # 1-2 条扩展查询
```

```python
@dataclass
class ExpandedQuery:
    query: str      # 扩展查询文本
    weight: float   # 权重（所有扩展查询权重之和 = 1）
```

**房型识别规则**: 
- 精确匹配已知房型列表（费尔蒙大床房/费尔蒙双床房/费尔蒙金尊大床房等）
- 同时提取模糊大类（大床房/双床房/金尊等）
- 若精确房型评论数 < 5 条，降级使用 fuzzy_room_type 过滤

---

### 3. 召回结果（RetrievalResult）

**产生时机**: 每路召回后，每条候选评论生成一条记录

```python
@dataclass
class RetrievalResult:
    comment_id: str          # 评论 ID
    source: str              # "vector" | "bm25" | "reverse" | "hyde"
    query_index: int         # 对应第几条查询（0=原始，1/2=扩展）
    rank: int                # 在该路该查询中的排名（从 1 开始）
    score: float             # 原始得分（向量相似度/BM25分数）
```

---

### 4. 融合候选（FusedCandidate）

**产生时机**: RRF 融合后，每条去重评论生成一条记录

```python
@dataclass
class FusedCandidate:
    comment_id: str
    rrf_score: float                     # RRF 融合得分，公式: Σ 1/(k+rank_i)，k=60
    sources: list[RetrievalResult]       # 该评论在各路的出现记录
    route_summary: str                   # 可读摘要，如 "向量:第3名(Q0) | BM25:第12名(Q1)"
```

---

### 5. 精排结果（RerankResult）

**产生时机**: Qwen3-Rerank 精排后

```python
@dataclass
class RerankResult:
    comment_id: str
    rerank_score: float      # 相关性得分（0-1）
    rrf_score: float         # 继承自 FusedCandidate
    composite_score: float   # 综合得分（见评分公式）
    route_summary: str       # 继承自 FusedCandidate
```

**综合评分公式**:
```
composite = (
    rerank_score  × 0.4  +
    quality_score × 0.25 +
    time_score    × 0.2  +
    length_score  × 0.05 +
    review_count_score × 0.05 +  # min(review_count/100, 1.0)
    useful_count_score × 0.05    # min(useful_count/10, 1.0)
)
```

时效性意图激活时，time 权重提升至 0.35，quality 降至 0.2，其余不变（总和保持 1.0）。

---

### 6. 问答结果（RAGResult）

**产生时机**: 流式生成完成后，汇总为最终输出对象

```python
@dataclass
class RAGResult:
    question: str
    answer: str                          # 完整回答文本
    intent: QueryIntent
    top_comments: list[RerankResult]     # Top-10 精排评论（含所有分数字段）
    latency: LatencyStats

@dataclass
class LatencyStats:
    intent_ms: float          # 意图检测+查询扩展耗时
    vector_ms: float          # 向量召回耗时
    bm25_ms: float            # BM25 召回耗时
    reverse_ms: float         # 反向Query召回耗时
    hyde_ms: float            # HyDE召回耗时（未启用时为 0）
    rrf_ms: float             # RRF融合耗时
    rerank_ms: float          # 精排耗时
    scoring_ms: float         # 综合评分耗时
    ttft_ms: float            # 首字延迟
    generation_ms: float      # 总生成耗时
```

---

## 持久化存储

| 存储 | 路径 | 内容 | 格式 |
|------|------|------|------|
| 评论向量库 | `rag/data/chroma_db/` | comment_db collection | ChromaDB PersistentClient |
| 反向Query向量库 | `rag/data/chroma_db/` | reverse_query_db collection | ChromaDB PersistentClient |
| BM25 索引 | `rag/data/bm25_index.pkl` | InvertedIndex 序列化 | pickle |

**ChromaDB collection 设计**:

`comment_db`:
- `ids`: comment_id
- `embeddings`: text-embedding-v4 (1024维)
- `documents`: comment 正文
- `metadatas`: `{room_type, fuzzy_room_type, quality_score, publish_date, rating}`

`reverse_query_db`:
- `ids`: `{comment_id}_q{i}`（一条评论对应 2-3 条 query）
- `embeddings`: query 文本的 embedding
- `documents`: query 文本
- `metadatas`: `{comment_id, room_type, fuzzy_room_type}`
