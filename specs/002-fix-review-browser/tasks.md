# Tasks: 评论浏览器修复与优化

**Input**: Design documents from `/specs/002-fix-review-browser/`
**Prerequisites**: plan.md, spec.md, research.md, quickstart.md

**Tests**: 未要求测试任务，本次修复不含测试阶段。

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Phase 1: Setup

**Purpose**: 无需项目初始化，项目已存在。本阶段为空。

（本次修复基于已有项目，无需 Setup 步骤。）

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 创建客户端数据获取容器，这是 US1 和 US2 的共同前提。

- [x] T001 创建客户端数据获取与状态管理容器 `components/ReviewContainer.tsx`：包含查询 state（page, sort, q, star, roomType, travelType, category）、fetch `/api/comments` 和 `/api/comments/filters` 的逻辑、loading 状态管理（顶部加载指示条）、URL 同步（`window.history.replaceState`）、渲染 FilterPanel/SearchBar/SortSelector/Pagination/ReviewList/EmptyState
- [x] T002 重构 `app/page.tsx` 为薄壳 Server Component：移除 async 数据获取逻辑，仅渲染 header（含更正后的酒店名称）和 `<ReviewContainer />`

**Checkpoint**: 页面基本框架就绪，但子组件仍需适配 props 驱动

---

## Phase 3: User Story 1+2 - 页面交互响应提升 + 按钮正常工作 (Priority: P1) 🎯 MVP

**Goal**: 所有筛选、排序、翻页、搜索操作快速响应，按钮点击正常工作，加载期间保留旧内容并显示顶部加载指示条。

**Independent Test**: 点击每个筛选/排序/翻页按钮，验证列表快速更新且无全页加载状态。

### Implementation

- [x] T003 [P] [US1] 重构 `components/FilterPanel.tsx`：移除 `useRouter/usePathname/useSearchParams`，改为接收 props（filters, activeStars, activeRoomType, activeTravelType, activeCategory）和回调（onStarToggle, onRoomTypeChange, onTravelTypeChange, onCategoryChange, onClearAll）
- [x] T004 [P] [US1] 重构 `components/SortSelector.tsx`：移除 `useRouter/usePathname/useSearchParams`，改为接收 props（current）和回调（onChange）
- [x] T005 [P] [US1] 重构 `components/SearchBar.tsx`：移除 `useRouter/usePathname/useSearchParams`，改为接收 props（value）和回调（onChange），保留 300ms 防抖逻辑
- [x] T006 [P] [US1] 重构 `components/Pagination.tsx`：移除 `useRouter/usePathname/useSearchParams`，改为接收 props（pagination）和回调（onPageChange）
- [x] T007 [US1] 在 `components/ReviewContainer.tsx` 中集成 T003-T006 的重构组件，连接回调到查询 state 更新逻辑，验证所有交互链路完整

**Checkpoint**: US1+US2 完成——所有交互按钮正常工作且快速响应，顶部加载指示条在请求期间显示

---

## Phase 4: User Story 3 - 房型筛选文字完整显示 (Priority: P2)

**Goal**: 房型筛选列表中所有房型名称完整可读，不被截断或遮挡。

**Independent Test**: 查看房型筛选列表，确认「费尔蒙家庭联通房-2间大床房」等长名称完整显示。

### Implementation

- [x] T008 [US3] 在 `components/FilterPanel.tsx` 的房型按钮中移除 `truncate` 类，改为 `whitespace-normal break-words`，确保长房型名称自动换行完整显示

**Checkpoint**: US3 完成——房型名称完整可读

---

## Phase 5: User Story 4 - 酒店名称更正 (Priority: P2)

**Goal**: 网页标题和页面头部正确显示「上海和平饭店」。

**Independent Test**: 查看浏览器标签页标题和页面头部，确认显示「上海和平饭店」。

### Implementation

- [x] T009 [P] [US4] 修改 `app/layout.tsx` 的 metadata：title 改为「上海和平饭店 · 住客评论」，description 中「花园酒店」改为「上海和平饭店」
- [x] T010 [P] [US4] 修改 `app/page.tsx` 头部标题：「花园酒店住客评论」改为「上海和平饭店住客评论」

**Checkpoint**: US4 完成——酒店名称正确

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 最终验证与清理

- [x] T011 运行 `npm run build` 验证构建成功，无 TypeScript 错误
- [x] T012 启动 `npm run dev`，按照 `quickstart.md` 中的10步验证步骤逐一验证所有修复

---

## Dependencies & Execution Order

### Phase Dependencies

- **Foundational (Phase 2)**: T001 → T002（T002 依赖 T001 创建的 ReviewContainer）
- **US1+US2 (Phase 3)**: T003/T004/T005/T006 可并行执行（不同文件），T007 依赖 T003-T006 全部完成
- **US3 (Phase 4)**: T008 可在 T003 完成后立即执行（同一文件 FilterPanel.tsx，但 T003 先完成）
- **US4 (Phase 5)**: T009/T010 可并行执行，且可与 Phase 3/4 并行
- **Polish (Phase 6)**: T011/T012 依赖所有前序任务完成

### User Story Dependencies

- **US1+US2 (P1)**: 依赖 Foundational（Phase 2）完成
- **US3 (P2)**: 依赖 T003（FilterPanel 重构）完成，因为修改同一文件
- **US4 (P2)**: 无依赖其他 US，可与 Phase 3/4 并行

### Parallel Opportunities

- T003 / T004 / T005 / T006 可全部并行（4个不同文件的重构）
- T009 / T010 可并行（2个不同文件的名称替换）
- US4（Phase 5）可与 US1+US2（Phase 3）并行执行

---

## Parallel Example: User Story 1+2

```text
# 并行重构4个组件（不同文件，无依赖）：
Task T003: "重构 FilterPanel.tsx 为 props 驱动"
Task T004: "重构 SortSelector.tsx 为 props 驱动"
Task T005: "重构 SearchBar.tsx 为 props 驱动"
Task T006: "重构 Pagination.tsx 为 props 驱动"

# 集成（依赖上述4个任务全部完成）：
Task T007: "在 ReviewContainer.tsx 中集成所有重构组件"
```

---

## Implementation Strategy

### MVP First (US1+US2)

1. Complete Phase 2: Foundational（T001-T002）
2. Complete Phase 3: US1+US2（T003-T007）
3. **STOP and VALIDATE**: 所有按钮可点击、响应速度快、加载指示条正常
4. 即可演示核心修复

### Incremental Delivery

1. Phase 2 → 客户端容器就绪
2. Phase 3 (US1+US2) → 核心交互修复 → 验证（MVP!）
3. Phase 4 (US3) → 房型文字修复 → 验证
4. Phase 5 (US4) → 名称更正 → 验证（可与 Phase 3/4 并行）
5. Phase 6 → 最终构建验证

---

## Notes

- US1 和 US2 合并为一个阶段，因为根因相同（Server Component → Client Component 重构）且修复不可拆分
- T008（房型文字修复）虽然简单，但必须在 T003 之后执行，因为 T003 会重写 FilterPanel.tsx 的大部分代码
- 所有修改限于前端代码，不涉及数据库或 API 路由变更
