# hotel-review 开发指南

自动生成自功能计划。最后更新: 2026-04-01

## 活跃技术栈

- TypeScript / Next.js 14+ (App Router)
- @insforge/sdk（后端数据库查询）
- Tailwind CSS（样式）
- InsForge 平台（数据库、部署）

## 项目结构

```text
app/                    # Next.js App Router 页面与 API Routes
components/             # React 组件（ReviewCard, FilterPanel 等）
lib/                    # 工具库（InsForge 客户端、类型定义、常量）
scripts/                # 数据导入脚本
public/                 # 静态资源与原始 CSV 数据
specs/001-review-browser/  # 功能规格与计划文档
```

## 常用命令

```bash
npm run dev          # 启动开发服务器
npm run build        # 构建生产版本
npm run lint         # ESLint 检查
```

## 代码风格

- TypeScript 严格模式
- ESLint + Prettier
- 所有界面文案、注释使用简体中文
- 遵循 frontend-design 技能规范
- 遵循项目宪法（.specify/memory/constitution.md）

## 当前功能

- 001-review-browser: 酒店评论浏览网页（筛选、搜索、图片、排序）

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->

## Active Technologies
- TypeScript 5.x / Next.js 16.2 (App Router) + @insforge/sdk, Tailwind CSS, React 19 (002-fix-review-browser)
- InsForge PostgreSQL (通过 @insforge/sdk 查询) (002-fix-review-browser)
- Python 3.10+ / Jupyter Notebook, ChromaDB, DashScope API (003-rag-qa-system)

## Recent Changes
- 002-fix-review-browser: Added TypeScript 5.x / Next.js 16.2 (App Router) + @insforge/sdk, Tailwind CSS, React 19
- 003-rag-qa-system: RAG 问答系统，ChromaDB 本地向量库 + BM25 + 四路召回 + RRF + Qwen3-Rerank + 流式生成
