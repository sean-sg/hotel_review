# 实现计划: 酒店评论浏览网页

**分支**: `001-review-browser` | **日期**: 2026-04-01 | **规格**: [spec.md](spec.md)
**输入**: 功能规格 `/specs/001-review-browser/spec.md`

## 概要

基于 Next.js 前端 + InsForge 后端，构建酒店评论浏览网页。将 `enriched_comments.csv`
（~3832 条记录）导入 InsForge 数据库 `comments` 表，前端通过 InsForge API 实现
分页查询、多条件筛选、关键词搜索和图片灯箱浏览。使用 frontend-design 技能规范
确保界面美观，遵循项目宪法的数据驱动与简洁实用原则。

## 技术上下文

**语言/版本**: TypeScript / Next.js 14+ (App Router)
**主要依赖**: Next.js, @insforge/sdk, Tailwind CSS
**存储**: InsForge 数据库（PostgreSQL 兼容）
**测试**: Jest + React Testing Library（单元）、Playwright（E2E）
**目标平台**: 现代浏览器（桌面 + 移动端）
**项目类型**: Web 应用（全栈）
**性能目标**: 首屏 < 3s，API 响应流畅无明显卡顿
**约束**: 所有界面中文、遵循 frontend-design 技能规范、InsForge 作为唯一后端
**规模**: ~3832 条评论，单表查询，单页面应用

## 宪法检查

*门控: Phase 0 研究前必须通过，Phase 1 设计后复查。*

| 原则 | 状态 | 说明 |
|------|------|------|
| I. 代码质量 | ✅ 通过 | ESLint + Prettier 配置于 Next.js 项目，TypeScript 强类型 |
| II. 测试标准 | ✅ 通过 | Jest 单元测试 + Playwright E2E 测试覆盖核心流程 |
| III. 用户体验 | ✅ 通过 | 中文界面、frontend-design 技能规范、Tailwind 响应式 |
| IV. 性能需求 | ✅ 通过 | InsForge 服务端分页、图片懒加载、无硬性阈值 |
| V. 数据驱动 | ✅ 通过 | 数据 100% 来自 CSV 导入，分类标签保留原始 LLM 结果 |
| VI. 简洁实用 | ✅ 通过 | Next.js 内置路由/SSR、InsForge 内置 API、Tailwind 内置工具类 |

## 项目结构

### 文档（本功能）

```text
specs/001-review-browser/
├── plan.md              # 本文件
├── research.md          # Phase 0 输出
├── data-model.md        # Phase 1 输出
├── quickstart.md        # Phase 1 输出
├── contracts/           # Phase 1 输出
└── tasks.md             # Phase 2 输出（/speckit.tasks 命令）
```

### 源代码（仓库根目录）

```text
app/
├── layout.tsx           # 根布局（字体、元数据、全局样式）
├── page.tsx             # 首页（评论列表主页面）
├── globals.css          # Tailwind 全局样式
└── api/                 # Next.js API Routes（代理 InsForge 查询）
    └── comments/
        └── route.ts     # GET /api/comments?page=&sort=&filter=&q=

components/
├── ReviewCard.tsx       # 评论卡片组件
├── FilterPanel.tsx      # 筛选面板组件
├── SearchBar.tsx        # 搜索栏组件
├── SortSelector.tsx     # 排序选择器组件
├── Pagination.tsx       # 分页组件
├── ImageLightbox.tsx    # 图片灯箱组件
└── EmptyState.tsx       # 空状态提示组件

lib/
├── insforge.ts          # InsForge SDK 初始化与查询封装
├── types.ts             # TypeScript 类型定义
└── constants.ts         # 分类体系映射、每页数量等常量

public/
└── enriched_comments.csv  # 原始数据文件（用于导入）

scripts/
└── import-data.ts       # 数据导入脚本（CSV → InsForge DB）
```

**结构决策**: 采用 Next.js App Router 单项目结构，API Routes 作为 BFF 层代理
InsForge 查询。组件扁平化放置于 `components/`，符合简洁实用原则。

## 数据导入方案

### 导入步骤

1. 使用 InsForge CLI 创建 `comments` 表（含所有字段 + 新增派生字段）
2. 编写 `scripts/import-data.ts` 脚本：
   - 读取 CSV 文件
   - 解析 categories JSON 数组，拆分为 category1/category2/category3
   - 将 score 映射为 star 整数字段（Math.max(1, Math.min(5, Math.floor(score)))）
   - 批量插入 InsForge 数据库
3. 执行导入脚本，验证数据完整性

### 分类体系映射

```text
大类 → 小类:
设施类: 房间设施、公共设施、餐饮设施
服务类: 前台服务、客房服务、退房/入住效率
位置类: 交通便利性、周边配套、景观/朝向
价格类: 性价比、价格合理性
体验类: 整体满意度、安静程度、卫生状况
```

前端筛选时，用户按大类筛选，系统自动匹配该大类下的所有小类。
constants.ts 中维护大类→小类的映射表。

## 复杂度追踪

> 无宪法违规，无需记录。
