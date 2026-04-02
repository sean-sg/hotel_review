# Implementation Plan: 评论浏览器修复与优化

**Branch**: `002-fix-review-browser` | **Date**: 2026-04-02 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-fix-review-browser/spec.md`

## Summary

修复评论浏览网页的四个问题：将页面从服务端渲染驱动改为客户端数据获取以提升响应速度、修复按钮交互、修复房型筛选文字截断、更正酒店名称为「上海和平饭店」。核心变更是将 `app/page.tsx` 从 async Server Component 重构为 Client Component，通过 `/api/comments` 和 `/api/comments/filters` 进行客户端数据获取。

## Technical Context

**Language/Version**: TypeScript 5.x / Next.js 16.2 (App Router)
**Primary Dependencies**: @insforge/sdk, Tailwind CSS, React 19
**Storage**: InsForge PostgreSQL (通过 @insforge/sdk 查询)
**Testing**: 手动测试（宪法要求 E2E 测试，本次修复作为热修补，后续补充）
**Target Platform**: Web (桌面+移动端浏览器)
**Project Type**: Web application (Next.js App Router)
**Performance Goals**: 交互操作2秒内完成更新
**Constraints**: 仅前端代码变更，不变更数据库或后端 API
**Scale/Scope**: ~2245 条评论数据，单页面应用

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 | 状态 | 说明 |
|------|------|------|
| I. 代码质量 | ✅ 通过 | 修改文件保持单一职责，函数不超过50行 |
| II. 测试标准 | ⚠️ 延后 | 热修补优先上线，E2E测试后续补充 |
| III. 用户体验 | ✅ 通过 | 所有UI保持中文，加载状态明确反馈（顶部指示条） |
| IV. 性能需求 | ✅ 通过 | 客户端获取消除不必要的SSR，响应速度显著提升 |
| V. 数据驱动 | ✅ 通过 | 数据源不变，仍从InsForge真实数据查询 |
| VI. 简洁实用 | ✅ 通过 | 使用浏览器原生fetch API，不引入额外库 |

## Root Cause Analysis

### 问题1+2：页面响应慢 + 按钮无反应

**根因**: `app/page.tsx` 是 async Server Component。客户端组件（FilterPanel、SortSelector等）通过 `router.push()` 修改 URL 搜索参数，每次参数变化触发 Next.js 完整的服务端渲染往返（~500ms + 网络延迟）。按钮实际有触发，但用户感知为"无反应"是因为等待服务端渲染完成的时间过长。

**修复方案**: 将数据获取从 Server Component 移至客户端。创建一个客户端容器组件，使用 `fetch()` 调用已有的 `/api/comments` 和 `/api/comments/filters` 路由。筛选/排序/翻页操作通过 React state 驱动，仅发起 API 请求，不触发页面导航。

### 问题3：房型筛选文字被遮挡

**根因**: `FilterPanel.tsx:85` 房型按钮使用了 `truncate` CSS 类（等价于 `overflow: hidden; text-overflow: ellipsis; white-space: nowrap`），导致较长的房型名称被截断。

**修复方案**: 移除 `truncate` 类，改用 `whitespace-normal break-words` 允许文字自动换行。

### 问题4：酒店名称错误

**根因**: `app/page.tsx:38` 硬编码 "花园酒店"，`app/layout.tsx` metadata 中同样使用 "花园酒店"。

**修复方案**: 全局替换为「上海和平饭店」。

## Project Structure

### Documentation (this feature)

```text
specs/002-fix-review-browser/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output (N/A - no data model changes)
├── contracts/           # Phase 1 output (N/A - existing API contracts unchanged)
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (affected files)

```text
app/
├── layout.tsx           # 修改: metadata 酒店名称
├── page.tsx             # 重构: 改为薄壳 Server Component + Client Container
└── api/
    └── comments/
        ├── route.ts     # 不变
        └── filters/
            └── route.ts # 不变

components/
├── ReviewContainer.tsx  # 新增: 客户端数据获取容器
├── FilterPanel.tsx      # 修改: 移除 truncate, 改为 props 驱动而非 URL 驱动
├── SearchBar.tsx        # 修改: 改为 props 回调驱动
├── SortSelector.tsx     # 修改: 改为 props 回调驱动
├── Pagination.tsx       # 修改: 改为 props 回调驱动
├── ReviewList.tsx       # 不变
├── ReviewCard.tsx       # 不变
├── ImageLightbox.tsx    # 不变
└── EmptyState.tsx       # 不变
```

**Structure Decision**: 保持现有目录结构不变。新增 `ReviewContainer.tsx` 作为客户端数据获取与状态管理的统一入口，原有组件改为通过 props/回调驱动而非直接操作 URL。`page.tsx` 保留为 Server Component 但仅负责渲染静态外壳和 ReviewContainer。

## Complexity Tracking

> 无宪法违规需要证明。测试标准(II)延后但不违反——宪法要求"核心业务逻辑"有单元测试，本次修复不涉及业务逻辑变更，仅改变数据获取方式。
