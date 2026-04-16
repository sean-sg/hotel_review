# 任务列表: 酒店评论智能问答系统

**输入**: `specs/003-rag-qa-system/` 下的设计文档  
**前置条件**: plan.md ✓ spec.md ✓ research.md ✓ data-model.md ✓

**说明**: 单元测试任务（T008-T011）为宪法原则 II「核心业务逻辑 MUST 具备单元测试」所要求，非可选项。

## 格式说明

- **[P]**: 可并行执行（不同文件，无前置依赖未完成的任务）
- **[USn]**: 对应 spec.md 中的用户故事编号

---

## Phase 1: 项目初始化

**目的**: 创建目录结构和依赖配置

- [ ] T001 创建 `rag/` 目录结构：`rag/lib/__init__.py`、`rag/tests/__init__.py`、`rag/data/.gitkeep`
- [ ] T002 创建 `rag/requirements.txt`，包含：`chromadb dashscope jieba pandas tqdm openai pytest`
- [ ] T003 [P] 更新项目根 `.gitignore`，追加 `rag/data/chroma_db/` 和 `rag/data/bm25_index.pkl`

---

## Phase 2: 基础模块（所有用户故事的前置条件）

**目的**: 实现共享工具模块，知识库构建和问答系统均依赖于此

**⚠️ 重要**: 此阶段完成前，任何用户故事均不可开始实现

- [ ] T004 实现 `rag/lib/config.py`：定义常量 `EMBED_MODEL="text-embedding-v4"`、`EMBED_DIM=1024`、`EMBED_BATCH=10`、`INTENT_MODEL="qwen-turbo"`、`RERANK_MODEL="gte-rerank"`、`GEN_MODEL="qwen-plus"`、`BM25_K1=1.5`、`BM25_B=0.75`、`TOP_K=50`、`RERANK_TOP_N=30`、`RRF_K=60`；`WEIGHTS_DEFAULT = {"rerank": 0.40, "quality": 0.25, "time": 0.20, "length": 0.05, "review_count": 0.05, "useful_count": 0.05}`；`WEIGHTS_TIME_SENSITIVE = {"rerank": 0.30, "quality": 0.20, "time": 0.35, "length": 0.05, "review_count": 0.05, "useful_count": 0.05}`（两者总和均为 1.0）；`VLLM_BASE_URL = os.getenv("VLLM_BASE_URL", "")`（空字符串表示未配置）；`VLLM_MODEL = os.getenv("VLLM_MODEL", "qwen")`（vLLM 启动时指定的模型名）；HyDE 系统提示词常量（要求生成≤150字假设住客评论）
- [ ] T005 [P] 实现 `rag/lib/embedding.py`：`EmbeddingClient` 类，方法 `embed_batch(texts: list[str]) -> list[list[float]]`（调用 DashScope TextEmbedding，从 `os.getenv("DASHSCOPE_API_KEY")` 读取 Key）和 `embed_single(text: str) -> list[float]`（复用 embed_batch）
- [ ] T006 [P] 实现 `rag/lib/bm25.py`：从 `RAG_reference/酒店评论知识库构建.ipynb` 移植 `InvertedIndex` 类，保留 `__init__`/`tokenize`/`build`/`search`/`save`/`load` 六个方法，用中文注释替换英文注释
- [ ] T007 [P] 实现 `rag/lib/scoring.py`：`parse_chinese_date(date_str: str) -> datetime | None`（正则 `r'(\d{4})年(\d{1,2})月(\d{1,2})日'`）；`compute_time_score(publish_date: datetime) -> float`（`math.exp(-days/180)`）；`compute_length_score(text: str) -> float`（`min(len(text)/500, 1.0)`）；`normalize_score(value, max_val) -> float`；`compute_composite_score(rerank, quality, time, length, review_count, useful_count, time_sensitive=False) -> float`（使用 config.py 中对应权重字典）
- [ ] T008 [P] 编写 `rag/tests/test_bm25.py`：测试 `InvertedIndex` 的 `build`→`search` 基本功能、`save`→`load` 往返一致性、空查询返回空列表、停用词过滤有效
- [ ] T009 [P] 编写 `rag/tests/test_scoring.py`：测试 `compute_composite_score` 在默认/时效权重下权重之和均为 1.0；测试 `compute_length_score` 边界值（0字、500字、1000字）
- [ ] T010 [P] 编写 `rag/tests/test_rrf.py`：测试 `rrf_fuse` 单路输入、多路输入去重、空列表输入；验证 RRF 公式 `1/(k+rank)` 计算正确（k=60）
- [ ] T011 [P] 编写 `rag/tests/test_date_parsing.py`：测试 `parse_chinese_date` 正常格式（「2025年3月28日」）、无月日（返回 None）、非中文格式（返回 None）
- [ ] T042 [P] 编写 `rag/tests/test_intent_fallback.py`：mock `openai.ChatCompletion` 使其返回非法 JSON，验证 `detect_intent_and_expand` 返回 `room_type=None`、`fuzzy_room_type=None`、`time_sensitivity=None`、`expanded_queries=[ExpandedQuery(query=原始问题, weight=1.0)]`，且不抛异常

**检查点**: 运行 `cd rag && python -m pytest tests/ -v`，T008-T011 + T042 所有用例通过后，进入用户故事实现

---

## Phase 3: 用户故事 1 — 知识库一次性构建 (P1) 🎯 MVP

**目标**: 运行 `001_知识库构建.ipynb` 后，三路索引（评论向量库/反向Query向量库/BM25索引）均可正常查询

**独立测试**: 仅运行 `001_知识库构建.ipynb`，最终单元格输出三个测试查询的 Top-3 结果，人工确认语义相关

- [ ] T012 [US1] 实现 `rag/lib/vector_store.py`：`CommentVectorStore` 类（`chromadb.PersistentClient`，collection 名 `comment_db`，cosine 距离，方法：`build(df, embedding_client, batch_size)`/`query(query_vec, top_k, room_type_filter=None) -> list[dict]`/`count() -> int`）；`ReverseQueryVectorStore` 类（collection 名 `reverse_query_db`，方法：`build(rows, embedding_client, batch_size)`/`query(query_vec, top_k, room_type_filter=None) -> list[dict]`/`count() -> int`）；两者共用同一个 PersistentClient（`rag/data/chroma_db/`）；`build` 方法检查 `count()` 与预期数量，相符则跳过（断点续建）
- [ ] T013 [US1] 创建 `rag/001_知识库构建.ipynb` Cell 1（Markdown 标题）+ Cell 2（环境初始化）：导入依赖；检查 `DASHSCOPE_API_KEY` 环境变量，缺失则抛出 `EnvironmentError`；初始化 `EmbeddingClient` 和两个 VectorStore；打印环境检查结果
- [ ] T014 [US1] `001_知识库构建.ipynb` Cell 3（数据加载）：读取 `public/enriched_comments.csv`，过滤 `keep_for_analysis=True`（输出过滤后条数）；将 `reverse_queries` 列从 JSON 字符串解析为 Python list；展示数据样本（前 3 行关键字段）
- [ ] T015 [US1] `001_知识库构建.ipynb` Cell 4（构建评论向量库）：调用 `CommentVectorStore.build(df, embedding_client, EMBED_BATCH)`；输出格式：`评论向量库：写入 N 条（或：已存在 N 条，跳过）`；记录耗时
- [ ] T016 [US1] `001_知识库构建.ipynb` Cell 5（构建反向 Query 向量库）：将每条评论的 `reverse_queries` 列表展开为独立行（id 格式：`{comment_id}_q{i}`）；调用 `ReverseQueryVectorStore.build(rows, embedding_client, EMBED_BATCH)`；输出写入条数和耗时
- [ ] T017 [US1] `001_知识库构建.ipynb` Cell 6（构建 BM25 索引）：实例化 `InvertedIndex(k1=BM25_K1, b=BM25_B)`；以 `{comment_id: comment_text}` 字典调用 `build()`；保存至 `rag/data/bm25_index.pkl`；输出词项数、文档数、平均文档长度
- [ ] T018 [US1] `001_知识库构建.ipynb` Cell 7（验证测试）：对三个测试查询（「酒店位置和交通」「餐厅早餐体验」「隔音和睡眠质量」）分别测试向量库、反向Query库、BM25索引，输出每路的 Top-3 评论片段（前50字）和得分

**检查点**: 仅凭 `001_知识库构建.ipynb` 即可独立验证用户故事 1 的所有验收场景

---

## Phase 4: 用户故事 2 — 意图感知问答 (P1)

**目标**: 对含房型词/时效词/通用问题，意图检测结果正确且扩展查询权重之和为 1

**独立测试**: 在 `002_问答系统.ipynb` 中修改 `question` 变量，运行至 Cell 3，观察意图输出字段

- [ ] T019 [US2] 实现 `rag/lib/intent.py`：`detect_intent_and_expand(question: str) -> QueryIntent`；使用 `qwen-turbo` 单次调用，System Prompt 要求返回 JSON（字段：`room_type`/`fuzzy_room_type`/`time_sensitivity`/`expanded_queries`）；已知房型列表（费尔蒙大床房/费尔蒙双床房/费尔蒙金尊大床房/和平大床房/和平双床房）在 Prompt 中提供；JSON 解析失败时优雅降级（返回全空意图 + 原始查询，权重 1.0，不抛异常）
- [ ] T020 [US2] 创建 `rag/002_问答系统.ipynb` Cell 1（Markdown 标题）+ Cell 2（加载索引）：检查 `DASHSCOPE_API_KEY`；加载 `public/enriched_comments.csv`（过滤后保存为 DataFrame，用于后续回查评论字段）；初始化 `EmbeddingClient`、两个 VectorStore（加载已有 collection）、`InvertedIndex`（load `rag/data/bm25_index.pkl`）；输出各索引加载状态和条数
- [ ] T021 [US2] `002_问答系统.ipynb` Cell 3（用户配置）：仅含两行可修改变量：`question = "..."` 和 `enable_hyde = True`；配套 Markdown Cell 说明各配置项含义
- [ ] T022 [US2] `002_问答系统.ipynb` Cell 4（意图检测展示）：调用 `detect_intent_and_expand(question)` 并计时；使用 `print` 格式化输出：`🔍 意图检测结果\n- 精确房型: ...\n- 模糊大类: ...\n- 时效性: ...\n📝 扩展查询:\n  Q0 (原始, 权重 X.X): ...\n  Q1 (扩展, 权重 X.X): ...`；时效意图 `recent` 时以中文标注「近期评论优先」

**检查点**: 用户故事 2 可独立测试——仅通过 Cell 1-4 即可验证意图检测输出

---

## Phase 5: 用户故事 3 — 四路并行召回与 RRF 融合 (P1)

**目标**: 四路召回并发运行，RRF 融合后每条评论标注来源路由

**独立测试**: 运行 `002_问答系统.ipynb` 至 Cell 6，输出的「召回路由」中向量/BM25/反向 三路皆有标注

- [ ] T023 [US3] 创建 `rag/lib/retrieval.py`，实现 `vector_recall(queries: list[ExpandedQuery], df: pd.DataFrame, vector_store: CommentVectorStore, intent: QueryIntent, top_k: int) -> list[RetrievalResult]`：对每条 query 调用 `vector_store.query(vec, top_k, room_type_filter=intent.room_type)`；按 query index 和排名构建 `RetrievalResult` 列表；返回所有 query 的结果合并列表
- [ ] T024 [US3] 在 `rag/lib/retrieval.py` 追加 `bm25_recall(queries, inverted_index, top_k) -> list[RetrievalResult]`：对每条 query 调用 `inverted_index.search(query.query, top_k)`；不做房型过滤；构建并返回 `RetrievalResult` 列表
- [ ] T025 [US3] 在 `rag/lib/retrieval.py` 追加 `reverse_query_recall(queries, df, reverse_store, intent, top_k) -> list[RetrievalResult]`：对每条 query 搜索 reverse_query_db，应用 `room_type_filter=intent.room_type`；通过 `comment_id` 回查 df 确认评论存在；去重（同一评论取最高分）；返回 `RetrievalResult` 列表（source="reverse"）
- [ ] T026 [US3] 在 `rag/lib/retrieval.py` 追加 `hyde_recall(queries, df, vector_store, embedding_client, top_k) -> list[RetrievalResult]`：根据每条 query 生成假设住客评论（≤150字，使用 config.py 中 HyDE 系统提示词）；LLM 客户端按以下逻辑选择：若 `config.VLLM_BASE_URL` 非空则使用 `OpenAI(api_key="EMPTY", base_url=VLLM_BASE_URL)` + `VLLM_MODEL`，否则使用 DashScope 兼容接口（`api_key=DASHSCOPE_API_KEY, base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"`）+ `INTENT_MODEL`；对生成文本调用 `embed_single`；不做房型过滤；返回 `RetrievalResult` 列表（source="hyde"）
- [ ] T027 [US3] 在 `rag/lib/retrieval.py` 追加 `parallel_recall(queries, df, vector_store, reverse_store, inverted_index, embedding_client, intent, enable_hyde, top_k) -> tuple[dict, dict]`：使用 `ThreadPoolExecutor(max_workers=4)` 并发提交四路任务；分别计时（`time.time()`）；`enable_hyde=False` 时跳过 hyde_recall，耗时记为 0；返回 `(results_by_source, latency_ms_by_source)`
- [ ] T028 [US3] 在 `rag/lib/retrieval.py` 追加 `rrf_fuse(results_by_source: dict, k: int = 60) -> list[FusedCandidate]`：将所有 `RetrievalResult` 按 comment_id 分组；每条结果贡献 `1/(k + rank)` 到对应评论的 RRF 分；生成 `route_summary` 字符串（如「向量:第3名(Q0) | BM25:第12名(Q1) | 反向:第5名(Q0)」）；返回按 RRF 分降序排列的 `FusedCandidate` 列表
- [ ] T029 [US3] `002_问答系统.ipynb` Cell 5（并行召回展示）：调用 `parallel_recall(...)` 并展示各路耗时；格式：`⏱️ 召回耗时\n- 向量召回: Xms (Q0: N条, Q1: M条)\n- BM25召回: Xms\n- 反向Query召回: Xms\n- HyDE召回: Xms（或"已跳过"）`
- [ ] T030 [US3] `002_问答系统.ipynb` Cell 6（RRF 融合展示）：调用 `rrf_fuse(...)` 并展示；输出 Top-10 融合候选的 comment_id、RRF 得分、召回路由摘要（表格或格式化 print）

**检查点**: 运行至 Cell 6，输出中至少 3 路有来源标注

---

## Phase 6: 用户故事 4 — 精排与流式生成 (P2)

**目标**: 流式逐字输出回答，末尾展示带完整评分的 Top-10 评论表格和各阶段延迟

**独立测试**: 运行完整 `002_问答系统.ipynb`，观察流式输出和最终汇总

- [ ] T031 [US4] 实现 `rag/lib/rerank.py`：`rerank(query: str, candidates: list[FusedCandidate], df: pd.DataFrame, top_n: int) -> list[RerankResult]`；调用 DashScope `gte-rerank` 模型（通过 `dashscope.TextReRank.call`）对 Top-N 候选与原始查询联合打分；捕获所有异常：失败时降级为 RRF 排序顺序，`rerank_score` 填充 `rrf_score`，并设置标志 `skipped=True`（调用方可在输出中标注「已跳过 Rerank」）
- [ ] T032 [US4] 实现 `rag/lib/generation.py`：`generate_streaming(question: str, top_comments: list[RerankResult], df: pd.DataFrame, intent: QueryIntent) -> tuple[str, float, float]`；构建 Prompt（包含用户问题 + Top-10 评论原文 + category_summaries 字段）；System Prompt 明确要求「只基于提供的评论作答，无相关评论时说明暂无直接反馈」；通过 openai 兼容接口 `stream=True` 逐字打印（`print(chunk, end="", flush=True)`）；记录首字 TTFT（ms）和总耗时（ms）；中断时 try/except 保留已输出部分并返回
- [ ] T033 [US4] `002_问答系统.ipynb` Cell 7（Rerank 展示）：调用 `rerank(question, fused[:RERANK_TOP_N], df)`；展示 Top-10 候选的 rerank_score vs rrf_score 对比；若 `skipped=True` 打印「⚠️ Rerank 已跳过，使用 RRF 排序」；记录 rerank 耗时
- [ ] T034 [US4] `002_问答系统.ipynb` Cell 8（综合评分展示）：从 df 中取 quality_score/publish_date/useful_count/review_count 字段；计算 `time_sensitive = intent.time_sensitivity is not None`（意图检测有时效字段则为 True）；调用 `compute_composite_score(..., time_sensitive=time_sensitive)` 计算每条候选综合分；按综合分降序排列，截取 Top-10；打印评分公式分解，时效模式下使用 WEIGHTS_TIME_SENSITIVE 权重显示（每条评论输出：`rerank×W=X + quality×W=Y + time×W=Z + ... = 总分`）
- [ ] T035 [US4] `002_问答系统.ipynb` Cell 9（流式生成）：调用 `generate_streaming(question, top10, df, intent)`；流式输出完成后换行；打印 `⏱️ TTFT: Xms | 总生成时间: Yms`
- [ ] T036 [US4] `002_问答系统.ipynb` Cell 10（完整输出汇总）：汇总所有阶段结果，按演示示例格式输出：`📊 各阶段延迟`（意图/各路召回/RRF/Rerank/评分/TTFT/总生成）；`🔍 意图检测结果`（三个字段）；`🏆 Top-10 参考评论`（Markdown 表格，列：序号/发布日期/房型/评分/质量分/RRF得分/Rerank得分/综合得分/召回路由/评论片段前30字）；`💬 模型回复`（完整回答文本）

**检查点**: `002_问答系统.ipynb` 全量运行不报错，输出包含 FR-010 规定的所有字段

---

## Phase 7: 收尾与边界情况

**目的**: 覆盖规格中的 5 个边界情况 + 最终质量验证

- [ ] T037 [P] 在 `rag/lib/retrieval.py` 的 `vector_recall` 和 `reverse_query_recall` 中添加房型放宽逻辑：若使用 `intent.room_type` 过滤后结果 < 5 条，自动改用 `intent.fuzzy_room_type` 重试；在返回的 `RetrievalResult` 中记录实际使用的过滤级别；`intent.py` 的输出结构中增加 `room_type_fallback: bool` 字段
- [ ] T038 [P] 在 `rag/lib/generation.py` 中添加低相关性检测：若 Top-10 评论的最高 RRF 分低于阈值（0.005），在传给 LLM 的 Prompt 中附加说明「评论库中暂无强相关反馈，请如实告知用户」
- [ ] T039 [P] 在 `rag/002_问答系统.ipynb` Cell 4 的意图检测调用处，包裹 try/except：查询扩展失败时将 `expanded_queries` 回退为仅含原始查询（权重 1.0）的列表，打印警告信息
- [ ] T040 安装 `pytest-cov`（`pip install pytest-cov`）；运行 `cd rag && python -m pytest tests/ -v --tb=short --cov=lib --cov-report=term-missing`；确保全部用例通过且核心模块（lib/bm25.py、lib/scoring.py、lib/intent.py）覆盖率 ≥ 80%；不足时补充缺失用例
- [ ] T041 按照 `specs/003-rag-qa-system/quickstart.md` 端到端验证：① 房型意图（「费尔蒙大床房的隔音怎么样」）② 时效意图（「最近住的客人评价如何」）③ 通用问题（「酒店的早餐怎么样」），三类场景各运行一次，确认不崩溃，输出包含 FR-010 所有字段

---

## 依赖关系与执行顺序

### 阶段依赖

- **Phase 1（初始化）**: 无依赖，立即开始
- **Phase 2（基础模块）**: 依赖 Phase 1 — **阻塞所有用户故事**
- **Phase 3（US1）**: 依赖 Phase 2 — 知识库构建可独立进行
- **Phase 4（US2）**: 依赖 Phase 2 — 可在 Phase 3 并行进行（`intent.py` 不依赖索引）
- **Phase 5（US3）**: 依赖 Phase 2 + Phase 3（索引已构建）+ Phase 4（意图结构已定义）
- **Phase 6（US4）**: 依赖 Phase 5 全部完成
- **Phase 7（收尾）**: 依赖 Phase 6

### 用户故事内部顺序

- lib/ 模块先于 Notebook 单元格
- 文件创建（T012, T023）先于同文件追加（T024-T028）
- 数据加载单元格先于业务单元格

### 并行机会

```bash
# Phase 2 可并行执行（不同文件）：
T005: rag/lib/embedding.py
T006: rag/lib/bm25.py
T007: rag/lib/scoring.py
T008: rag/tests/test_bm25.py
T009: rag/tests/test_scoring.py
T010: rag/tests/test_rrf.py
T011: rag/tests/test_date_parsing.py
T042: rag/tests/test_intent_fallback.py

# Phase 7 可并行执行（不同函数/不同文件）：
T037: retrieval.py 房型放宽
T038: generation.py 低相关性检测
T039: 002_问答系统.ipynb 查询扩展降级
```

---

## 实现策略

### MVP（仅用户故事 1）

1. 完成 Phase 1（初始化）
2. 完成 Phase 2（基础模块）— 关键阻塞点
3. 完成 Phase 3（US1 知识库构建）
4. **停止并验证**：运行 `001_知识库构建.ipynb`，确认三路索引可查询

### 递进交付

1. MVP（US1）→ 知识库可用
2. 加 US2 → 意图检测可演示
3. 加 US3 → 四路召回+RRF 可演示
4. 加 US4 → 完整问答流程可演示
5. Phase 7 收尾 → 边界情况覆盖，测试通过

---

## 说明

- `[P]` 任务操作不同文件，无前置未完成依赖，可同时执行
- `[USn]` 标签建立任务与用户故事的追溯关系
- 每个用户故事阶段末尾的检查点是独立可测试的交付物
- 先写单元测试（T008-T011），再实现对应模块（T005-T007）验证测试通过
- 提交顺序建议：Phase 1/2 → Phase 3（US1 完整可运行）→ Phase 4/5/6 → Phase 7
