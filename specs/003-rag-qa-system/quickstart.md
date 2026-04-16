# 快速开始: 酒店评论智能问答系统

**功能分支**: `003-rag-qa-system`

---

## 前置条件

1. Python 3.10+，Jupyter Notebook / JupyterLab
2. DashScope API Key（阿里云百炼平台申请）
3. `public/enriched_comments.csv` 已存在

## 安装依赖

```bash
pip install chromadb dashscope jieba pandas tqdm openai
```

## 配置环境变量

```bash
export DASHSCOPE_API_KEY="sk-..."

# 可选：HyDE 使用本地 vLLM 以节省线上 token（不设则自动回退到 qwen-turbo）
export VLLM_BASE_URL="http://localhost:8000/v1"   # vLLM 服务地址
export VLLM_MODEL="qwen"                           # vLLM 启动时指定的模型名
```

或在 `.env.local` 中配置（已在 `.gitignore` 中排除，不会提交）。

> **提示**：`VLLM_MODEL` 需与 vLLM 启动命令中 `--model` 参数对应的模型名一致，可通过 `curl http://localhost:8000/v1/models` 确认。

## 步骤 1：构建知识库（一次性）

打开 `rag/001_知识库构建.ipynb`，按顺序运行所有单元格。

预期输出：
```
评论向量库：写入 1952 条（或跳过，已存在）
反向 Query 库：写入约 5000 条
BM25 索引：构建完成，保存至 rag/data/bm25_index.pkl
```

## 步骤 2：运行问答系统

打开 `rag/002_问答系统.ipynb`，在第一个代码单元格设置问题：

```python
question = "费尔蒙大床房的隔音怎么样？"
enable_hyde = True   # 是否启用 HyDE 召回
```

运行所有单元格，观察流式输出与最终汇总。

## 运行单元测试

```bash
cd rag
python -m pytest tests/ -v
```

---

## 目录结构

```text
rag/
├── 001_知识库构建.ipynb
├── 002_问答系统.ipynb
├── lib/            # 共享模块
├── tests/          # 单元测试
└── data/           # 持久化数据（gitignored）
```
