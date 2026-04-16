# 实现计划: 酒店评论智能问答系统

**分支**: `003-rag-qa-system` | **日期**: 2026-04-15 | **规格**: [spec.md](./spec.md)  
**输入**: 功能规格 `specs/003-rag-qa-system/spec.md`

---

## 摘要

基于 `public/enriched_comments.csv` 中的上海和平饭店住客评论，构建两个 Jupyter Notebook：

1. **知识库构建 Notebook**（一次性）：读取 CSV → 过滤质量合格评论 → 构建评论向量库（ChromaDB）+ 反向 Query 向量库（ChromaDB）+ BM25 倒排索引（pickle）
2. **问答系统 Notebook**（每次问答）：意图检测 → 查询扩展 → 四路并行召回（向量/BM25/反向Query/HyDE）→ RRF 融合 → Qwen3-Rerank 精排 → 综合评分 → 流式生成回答

全部通过 DashScope API（单一 API Key），本地 ChromaDB 存储，无云端向量数据库依赖。

---

## Technical Context

**Language/Version**: Python 3.10+  
**Primary Dependencies**: chromadb, dashscope, jieba, pandas, tqdm, openai（DashScope 兼容接口）  
**Storage**: ChromaDB（本地持久化，`rag/data/chroma_db/`） + pickle（BM25，`rag/data/bm25_index.pkl`）  
**Testing**: pytest（`rag/tests/`，覆盖核心业务逻辑）  
**Target Platform**: Jupyter Notebook（本地运行）  
**Performance Goals**: TTFT ≤ 5s；四路并行召回总耗时 ≤ 10s  
**Constraints**: 仅需 `DASHSCOPE_API_KEY` 环境变量；embedding batch=10（模型限制）  
**Scale/Scope**: 1952 条有效评论，约 5000 条反向 Query；单次问答无并发要求

---

## Constitution Check

### 门控评估（实施前）

| 原则 | 状态 | 说明 |
|------|------|------|
| I. 代码质量 — API Key 环境变量 | ✅ PASS | 所有 Key 通过 `os.getenv()` 读取，无硬编码 |
| I. 代码质量 — 函数 ≤50 行 | ✅ PASS | 各模块拆分至独立函数，复杂逻辑（BM25 build）已在参考实现中验证 |
| I. 代码质量 — 中文注释 | ✅ PASS | 所有 lib/ 模块使用简体中文注释 |
| II. 测试标准 — 核心逻辑单元测试 ≥80% | ✅ PASS | `rag/tests/` 覆盖：BM25、RRF公式、评分公式、日期解析 |
| II. 测试标准 — 集成测试 | ⚠️ 豁免 | Notebook 本身即为可执行的集成验证，无 InsForge 后端交互 |
| III. 用户体验 — 中文界面 | ✅ PASS | Notebook 输出全部中文，无 Web UI |
| IV. 性能 — 异步处理大数据集 | ✅ PASS | 知识库构建使用 tqdm 进度条；问答使用 ThreadPoolExecutor 并行 |
| V. 数据驱动 — AI 回答引用来源 | ✅ PASS | FR-010/FR-011 强制展示 Top-10 引用评论及来源路由 |
| V. 数据驱动 — 禁止幻觉 | ✅ PASS | System Prompt 明确要求只基于提供的评论作答 |
| VI. 简洁实用 — 禁止过度工程化 | ✅ PASS | 无抽象工厂/插件架构；`lib/` 扁平结构，8个模块 |
| VI. 简洁实用 — 禁止功能重叠库 | ✅ PASS | BM25 自实现（避免 rank-bm25 与 jieba 混用），无冗余依赖 |

**门控结果**: 全部通过，可进入实现阶段。

---

## Project Structure

### 文档（本功能）

```text
specs/003-rag-qa-system/
├── spec.md          # 功能规格
├── plan.md          # 本文件
├── research.md      # Phase 0 技术调研
├── data-model.md    # Phase 1 数据模型
├── quickstart.md    # Phase 1 快速开始
└── tasks.md         # Phase 2 任务列表（/speckit.tasks 生成）
```

### 源代码（仓库根目录）

```text
rag/
├── 001_知识库构建.ipynb        # 知识库构建（一次性运行）
├── 002_问答系统.ipynb          # 问答系统（每次问答）
├── lib/
│   ├── __init__.py
│   ├── config.py               # 常量：模型名、K值、权重、批量大小
│   ├── embedding.py            # EmbeddingClient（text-embedding-v4，batch=10）
│   ├── vector_store.py         # ChromaDB 封装（comment_db + reverse_query_db）
│   ├── bm25.py                 # InvertedIndex（jieba + 自实现 BM25，k1=1.5 b=0.75）
│   ├── intent.py               # 意图检测 + 查询扩展（单次 LLM 调用，qwen-turbo）
│   ├── retrieval.py            # 四路召回 + RRF 融合（ThreadPoolExecutor）
│   ├── rerank.py               # Qwen3-Rerank 精排封装（gte-rerank）
│   ├── scoring.py              # 综合评分公式 + 日期解析
│   └── generation.py           # 流式生成封装（qwen-plus，TTFT 计时）
├── tests/
│   ├── test_bm25.py            # InvertedIndex 单元测试
│   ├── test_scoring.py         # 评分公式单元测试
│   ├── test_rrf.py             # RRF 融合逻辑单元测试
│   └── test_date_parsing.py    # 中文日期解析单元测试
└── data/                       # gitignored
    ├── chroma_db/              # ChromaDB 持久化
    └── bm25_index.pkl          # BM25 索引

public/
└── enriched_comments.csv       # 原始数据（已存在，只读）
```

**结构决策**: 单 `rag/` 目录，lib/ 扁平，两个 Notebook 共享工具模块。不创建抽象层、无插件结构。

---

## 实现阶段规划

### 阶段 A: 基础模块（lib/）

顺序依赖：`config` → `embedding` → `vector_store` → `bm25` → `scoring` → `intent` → `retrieval` → `rerank` → `generation`

**A1 - config.py**
- 模型名常量：`EMBED_MODEL`, `INTENT_MODEL`, `RERANK_MODEL`, `GEN_MODEL`
- BM25 参数：`BM25_K1=1.5`, `BM25_B=0.75`
- 召回参数：`TOP_K=50`, `RERANK_TOP_N=30`, `RRF_K=60`
- 评分权重：`WEIGHTS_DEFAULT`, `WEIGHTS_TIME_SENSITIVE`
- HyDE 提示词常量

**A2 - embedding.py**
- `EmbeddingClient.embed_batch(texts) → list[list[float]]`（从参考实现移植，调整为 ChromaDB 格式）
- `EmbeddingClient.embed_single(text) → list[float]`（便捷方法）

**A3 - vector_store.py**
- `CommentVectorStore`: 封装 comment_db collection（upsert/query/count）
- `ReverseQueryVectorStore`: 封装 reverse_query_db collection（upsert/query）
- 两者共用同一个 `chromadb.PersistentClient`
- 断点续建：`count()` 检查 → 跳过或 upsert

**A4 - bm25.py**
- 直接移植参考实现的 `InvertedIndex` 类（无修改）
- 验证：save/load 往返测试

**A5 - scoring.py**
- `parse_chinese_date(date_str) → datetime`：正则解析「2025年3月28日」
- `compute_time_score(publish_date) → float`：`exp(-days/180)`
- `compute_composite_score(rerank, quality, time, length, review_count, useful_count, time_sensitive) → float`
- `normalize_score(value, max_val) → float`

**A6 - intent.py**
- `detect_intent_and_expand(query) → QueryIntent`
- 单次 `qwen-turbo` 调用，JSON 模式输出
- 优雅降级：JSON 解析失败 → 返回空意图 + 原始查询（权重 1.0）

**A7 - retrieval.py**
- `vector_recall(queries, intent, top_k) → list[RetrievalResult]`
- `bm25_recall(queries, top_k) → list[RetrievalResult]`
- `reverse_query_recall(queries, intent, top_k) → list[RetrievalResult]`
- `hyde_recall(queries, top_k) → list[RetrievalResult]`（含 LLM 生成假设评论）
- `parallel_recall(queries, intent, enable_hyde) → dict[str, list[RetrievalResult]]`（ThreadPoolExecutor）
- `rrf_fuse(recall_results, k=60) → list[FusedCandidate]`

**A8 - rerank.py**
- `rerank(query, candidates, top_n) → list[RerankResult]`（gte-rerank via DashScope）
- 优雅降级：API 失败 → 返回 RRF 排序结果，标注「已跳过 Rerank」

**A9 - generation.py**
- `generate_streaming(query, top_comments, intent) → (answer, ttft_ms, total_ms)`
- System Prompt：强制基于评论作答，禁止幻觉
- 流式输出：逐字打印，计时 TTFT

### 阶段 B: Notebook 1（知识库构建）

`rag/001_知识库构建.ipynb` 单元格顺序：

1. 环境初始化（导入、环境变量检查）
2. 加载数据（CSV 读取 + keep_for_analysis 过滤）
3. 构建评论向量库（CommentVectorStore.build）
4. 展开 reverse_queries 字段，构建反向 Query 向量库
5. 构建 BM25 索引（InvertedIndex.build + save）
6. 验证测试（三个测试查询，输出 Top-3 结果）

### 阶段 C: Notebook 2（问答系统）

`rag/002_问答系统.ipynb` 单元格顺序：

1. 环境初始化 + 加载已有索引
2. **配置单元格**（用户填写 `question` 和 `enable_hyde`）
3. 意图检测 + 查询扩展（计时）
4. 四路并行召回（计时各路）
5. RRF 融合
6. Rerank 精排（计时）
7. 综合评分 + 排序
8. 流式生成回答（TTFT 计时）
9. 完整输出汇总（意图 / 延迟 / Top-10 评论表格 / 回答文本）

### 阶段 D: 单元测试

`rag/tests/` 中四个测试文件，覆盖：
- BM25 build/search/save/load 往返
- RRF 公式边界（单路、空列表、同分）
- 评分公式权重求和验证（= 1.0）
- 中文日期解析（正常格式、缺失月/日、未知格式 → None）

---

## 关键技术决策摘要

（详见 [research.md](./research.md)）

| 问题 | 决策 |
|------|------|
| 向量 DB | ChromaDB 本地持久化（替代参考中的 DashVector） |
| Embedding | text-embedding-v4, dim=1024, batch=10 |
| BM25 | 自实现 InvertedIndex（移植参考代码） |
| 并行召回 | ThreadPoolExecutor（Notebook 兼容，无 asyncio event loop 问题） |
| 意图检测 + 查询扩展 | 单次 qwen-turbo 调用，JSON 输出 |
| HyDE 文档类型 | 假设住客评论，≤150 字 |
| 排序公式 | rerank×0.4 + quality×0.25 + time×0.2 + length×0.05 + review_count×0.05 + useful_count×0.05 |
| 流式生成 | qwen-plus，openai 兼容 stream=True |
