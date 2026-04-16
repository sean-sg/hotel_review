# 技术调研报告: 酒店评论智能问答系统

**功能分支**: `003-rag-qa-system`  
**生成日期**: 2026-04-15  
**来源**: 参考 RAG_reference/ 下的三个示例 Notebook

---

## 决策 1: 向量数据库选型

**决策**: 全部使用 **ChromaDB（本地持久化）**，替代参考实现中的 DashVector（云端）

**理由**: 
- 规格明确要求「使用本地向量数据库，不依赖云端服务」
- ChromaDB 支持持久化到磁盘，重启后直接加载，无需重建
- 参考实现（知识库构建.ipynb）已展示 ChromaDB 初始化方式：`chromadb.PersistentClient(path="data/chroma_db")`
- 只需 `DASHSCOPE_API_KEY` 一个环境变量

**被排除的方案**: DashVector（需要额外 API Key + 云端 endpoint，违反假设）

---

## 决策 2: Embedding 模型与参数

**决策**: `text-embedding-v4`（DashScope），维度 **1024**，批量大小 **10**

**理由**:
- 参考实现 `EmbeddingClient` 使用此模型，batch size=10 是该模型的限制
- 1024 维在精度和效率间取得平衡；ChromaDB 默认余弦距离（`hnsw:space: cosine`）

**接口**:
```python
TextEmbedding.call(api_key=..., model="text-embedding-v4", input=texts, dimension=1024)
```

---

## 决策 3: BM25 实现方案

**决策**: 使用参考实现中的自定义 `InvertedIndex` 类（jieba 分词 + 自实现 BM25，k1=1.5, b=0.75）

**理由**:
- 参考实现已提供完整、经过测试的 `InvertedIndex` 类，包含 build/search/save/load 方法
- 自实现便于控制分词细节（停用词过滤、非中英文字符过滤）
- 相比 `rank-bm25` 库，自实现减少依赖，符合宪法"简洁实用"原则

**持久化**: `pickle` 序列化到 `rag/data/bm25_index.pkl`

---

## 决策 4: LLM 模型选型（各模块）

| 模块 | 模型 | 理由 |
|------|------|------|
| 意图检测 + 查询扩展 | `qwen-turbo` | 结构化 JSON 输出，速度快，成本低 |
| HyDE 假设评论生成 | 本地 vLLM（`VLLM_BASE_URL` + `VLLM_MODEL` 环境变量）| 节省线上 token 成本；vLLM 提供 OpenAI 兼容接口，无需修改调用结构；未设置时回退到 `qwen-turbo` |
| Rerank 精排 | `gte-rerank`（DashScope）| 规格指定 Qwen3-Rerank，DashScope 对应模型名 |
| 最终问答生成 | `qwen-plus` | 流式输出，平衡质量与速度 |

**API 调用方式**: 所有调用均通过 `openai`-兼容接口或 `dashscope` SDK，API Key 来自 `DASHSCOPE_API_KEY` 环境变量

---

## 决策 5: 并行召回机制

**决策**: 使用 `concurrent.futures.ThreadPoolExecutor` 并行执行四路召回

**理由**:
- Jupyter Notebook 环境中 `asyncio.gather` 需要特殊处理（event loop 冲突）
- `ThreadPoolExecutor` 在 Notebook 中无兼容性问题，I/O 密集型任务（API 调用）适合线程池
- 四路召回相互独立，可完全并行

**实现模式**:
```python
with ThreadPoolExecutor(max_workers=4) as executor:
    futures = {
        "vector": executor.submit(vector_recall, queries, intent),
        "bm25":   executor.submit(bm25_recall, queries),
        "reverse": executor.submit(reverse_recall, queries, intent),
        "hyde":   executor.submit(hyde_recall, queries) if enable_hyde else None,
    }
```

---

## 决策 6: 意图检测与查询扩展（合并调用）

**决策**: 单次 LLM 调用同时完成意图检测 + 查询扩展，返回统一 JSON

**理由**: 减少 API 调用次数（节省延迟），两者上下文高度重合

**输出结构**:
```json
{
  "intent": {
    "room_type": "费尔蒙大床房",
    "fuzzy_room_type": "大床房",
    "time_sensitivity": "recent"
  },
  "expanded_queries": [
    {"query": "费尔蒙大床房隔音效果", "weight": 0.6},
    {"query": "大床房噪音防音评价", "weight": 0.4}
  ]
}
```

---

## 决策 7: 反向 Query 索引构建

**决策**: 将每条评论的 `reverse_queries` 字段（JSON 数组，2-3条）展开后，为每条 query 生成 embedding 并存入 **独立的 ChromaDB collection**（`reverse_query_db`）

**字段映射**: query text → embedding，metadata 存储 `comment_id`（用于回查原始评论）

**召回逻辑**: 用用户查询搜索 reverse_query_db → 通过 comment_id 关联回原始评论 DataFrame

---

## 决策 8: 日期解析与时效性得分

**决策**: 使用正则 `r'(\d{4})年(\d{1,2})月(\d{1,2})日'` 解析中文日期，时效性得分采用指数衰减：

```python
import math
days_ago = (today - publish_date).days
time_score = math.exp(-days_ago / 180)  # 180天半衰期
```

当检测到时效性意图时，采用 `WEIGHTS_TIME_SENSITIVE`：

| 维度 | 默认权重 | 时效权重 | 变化 |
|------|---------|---------|------|
| rerank | 0.40 | 0.30 | −0.10 |
| quality | 0.25 | 0.20 | −0.05 |
| time | 0.20 | 0.35 | +0.15 |
| length | 0.05 | 0.05 | — |
| review_count | 0.05 | 0.05 | — |
| useful_count | 0.05 | 0.05 | — |
| **合计** | **1.00** | **1.00** | ✓ |

rerank 与 quality 共同让出 0.15 给 time，确保权重总和恒为 1.0。

---

## 决策 9: ChromaDB 断点续建策略

**决策**: 构建前检查 collection 中现有文档数量；若与预期数量一致则跳过，否则执行 upsert（不删重建）

```python
existing = collection.count()
if existing >= expected_count:
    print(f"已存在 {existing} 条，跳过构建")
else:
    # upsert 差量数据
```

---

## 决策 10: 目录与文件结构

**决策**: 在 `rag/` 目录下组织所有 Notebook 和模块

```text
rag/
├── 001_知识库构建.ipynb     # Notebook 1：一次性构建知识库
├── 002_问答系统.ipynb       # Notebook 2：每次问答入口
├── lib/
│   ├── __init__.py
│   ├── config.py            # 常量（模型名、K值、权重公式）
│   ├── embedding.py         # EmbeddingClient 封装
│   ├── vector_store.py      # ChromaDB 封装（comment_db + reverse_query_db）
│   ├── bm25.py              # InvertedIndex 类
│   ├── intent.py            # 意图检测 + 查询扩展（单次 LLM 调用）
│   ├── retrieval.py         # 四路召回 + RRF 融合
│   ├── rerank.py            # Qwen3-Rerank 封装
│   ├── scoring.py           # 综合评分公式
│   └── generation.py        # 流式生成封装
├── tests/
│   ├── test_bm25.py         # InvertedIndex 单元测试
│   ├── test_scoring.py      # 评分公式单元测试
│   ├── test_rrf.py          # RRF 融合逻辑单元测试
│   └── test_date_parsing.py # 中文日期解析单元测试
└── data/                    # gitignored
    ├── chroma_db/           # ChromaDB 持久化目录
    └── bm25_index.pkl       # BM25 索引
```

**理由**: lib/ 模块解耦，两个 Notebook 共享同一套工具代码；tests/ 满足宪法 II 对核心业务逻辑测试的要求
