# 任务列表: 酒店评论浏览网页

**输入**: `/specs/001-review-browser/` 中的设计文档
**前置条件**: plan.md、spec.md、data-model.md、contracts/api.md、research.md

**组织方式**: 任务按用户故事分组，每个故事可独立实现和测试。

## 格式: `[ID] [P?] [Story] 描述`

- **[P]**: 可并行执行（不同文件，无未完成依赖）
- **[Story]**: 对应用户故事（US1–US4）
- 所有任务包含精确文件路径

---

## 第一阶段: 项目初始化

**目标**: 创建 Next.js 项目基础结构，配置开发环境

- [ ] T001 使用 `npx create-next-app@latest . --typescript --tailwind --app --src-dir=false --eslint` 初始化 Next.js 14 项目
- [ ] T002 安装依赖：`npm install @insforge/sdk papaparse` 和 `npm install -D @types/papaparse ts-node`
- [ ] T003 [P] 创建 `.env.local` 文件，添加 `INSFORGE_PROJECT_URL` 和 `INSFORGE_API_KEY` 占位变量
- [ ] T004 [P] 创建目录结构：`components/`、`lib/`、`scripts/`
- [ ] T005 [P] 配置 `tsconfig.json`：确保严格模式开启，添加 `scripts` 到 include 路径

---

## 第二阶段: 基础设施（阻塞所有用户故事）

**目标**: InsForge 数据库表创建、数据导入、类型定义与共享工具

**⚠️ 关键**: 所有用户故事实现前必须完成此阶段

- [ ] T006 使用 InsForge CLI/MCP 在 InsForge 数据库中创建 `comments` 表，字段定义见 data-model.md（含 comment:Text, images:JSON, score:Float, star:Integer, publish_date:Date, room_type:String, travel_type:String, useful_count:Integer, review_count:Integer, comment_len:Integer, score_num:Float, review_count_log:Float, useful_count_log:Float, comment_len_log:Float, bed_type:String, room_level:String, quality_score:Integer, keep_for_analysis:Boolean, categories:JSON, category1:String, category2:String, category3:String, category_summaries:JSON, reverse_queries:JSON, cached_tokens:Integer）
- [ ] T007 创建 `lib/types.ts`：定义 `Comment`、`Pagination`、`FilterOptions`、`CommentQuery` 等 TypeScript 接口，与 data-model.md 和 contracts/api.md 完全一致
- [ ] T008 [P] 创建 `lib/constants.ts`：定义 `CATEGORY_MAP`（大类→小类映射）、`PAGE_SIZE=20`、`SORT_OPTIONS` 常量，映射内容见 plan.md 分类体系
- [ ] T009 [P] 创建 `lib/insforge.ts`：初始化 InsForge SDK 客户端，封装 `queryComments(query: CommentQuery)` 和 `getFilterOptions()` 函数，使用环境变量读取配置
- [ ] T010 编写 `scripts/import-data.ts`：读取 `public/enriched_comments.csv`，解析所有字段，派生 star（Math.max(1, Math.min(5, Math.floor(score)))）和 category1/2/3（从 categories 数组按索引提取），批量写入 InsForge `comments` 表
- [ ] T011 执行数据导入脚本 `npx ts-node scripts/import-data.ts`，验证 InsForge 控制台中 comments 表有 ~3832 条记录，抽查 5 条数据核对字段准确性
- [ ] T012 [P] 创建 `app/api/comments/route.ts`：实现 GET /api/comments 端点，解析 page、pageSize、sort、q、star、roomType、travelType、category 参数，调用 `lib/insforge.ts` 查询，返回 `{data, pagination}` 格式，参见 contracts/api.md
- [ ] T013 [P] 创建 `app/api/comments/filters/route.ts`：实现 GET /api/comments/filters 端点，从数据库动态提取 roomTypes、travelTypes 去重列表，结合 constants.ts 的 CATEGORY_MAP 返回完整筛选选项
- [ ] T014 创建 `components/EmptyState.tsx`：空状态提示组件，接受 `message` 属性，显示图标和友好的中文提示文案
- [ ] T015 创建 `app/globals.css` 和 `app/layout.tsx`：配置 Tailwind 全局样式，设置中文字体（Noto Sans SC 或系统中文字体），定义页面元数据（标题：「花园酒店住客评论」）

**检查点**: API 端点可访问，数据库有数据，类型定义完整 → 用户故事实现可开始

---

## 第三阶段: 用户故事 1 - 浏览评论列表 (优先级: P1) 🎯 MVP

**目标**: 首页展示评论卡片列表，含评分、内容、日期、房型、出行类型、分类标签

**独立测试**: 打开 http://localhost:3000，不进行任何操作，即可看到评论卡片列表，
数据与 InsForge 数据库一致，支持排序切换和分页

### 用户故事 1 实现

- [ ] T016 [P] [US1] 创建 `components/ReviewCard.tsx`：评论卡片组件，接受 `Comment` 类型属性，展示评分星级（1–5星图标）、评论内容（超过200字折叠，显示「展开全文」按钮）、发布日期、房型标签、出行类型标签、分类彩色标签；点击分类标签展开/折叠对应 category_summaries 摘要
- [ ] T017 [P] [US1] 创建 `components/SortSelector.tsx`：排序选择器，提供「最新」（date_desc）、「最早」（date_asc）、「评分最高」（score_desc）、「最多点赞」（useful_desc）四个选项，默认选中「最新」
- [ ] T018 [P] [US1] 创建 `components/Pagination.tsx`：分页组件，接受 `page`、`totalPages` 属性，显示上一页/下一页按钮和当前页码，页码超出范围时禁用对应按钮
- [ ] T019 [US1] 创建 `app/page.tsx`：首页服务端组件，从 URL 参数读取 page 和 sort，调用 `/api/comments` 获取数据，渲染 SortSelector、评论卡片列表（使用 ReviewCard）、Pagination，无数据时渲染 EmptyState；展示「共 N 条评论」统计
- [ ] T020 [US1] 在 `app/page.tsx` 中为 SortSelector 和 Pagination 添加客户端交互：切换排序或翻页时更新 URL 查询参数（使用 `useRouter` 和 `useSearchParams`），触发页面重新请求

**检查点**: 用户故事 1 独立可用 — 评论列表可浏览、可翻页、可切换排序

---

## 第四阶段: 用户故事 2 - 按条件筛选评论 (优先级: P2)

**目标**: 筛选面板支持按评分（星级）、房型、出行类型、分类标签筛选，条件可叠加

**独立测试**: 在筛选面板中选择任一条件，列表立即更新为匹配结果，显示「共 N 条」，
点击「清除筛选」后恢复全部评论

### 用户故事 2 实现

- [ ] T021 [US2] 创建 `components/FilterPanel.tsx`：筛选面板客户端组件，调用 `/api/comments/filters` 获取选项，渲染星级筛选（1–5星复选框）、房型下拉选择、出行类型下拉选择、分类大类多选；每次选择后更新 URL 查询参数；提供「清除所有筛选」按钮；当任一筛选生效时显示醒目的已筛选状态标识
- [ ] T022 [US2] 更新 `app/page.tsx`：从 URL 参数中读取 star、roomType、travelType、category 筛选参数，传入 `/api/comments` 请求，将 FilterPanel 组件加入页面布局（桌面端左侧边栏，移动端顶部折叠区域）

**检查点**: 用户故事 1 + 2 独立可用 — 筛选与浏览均正常工作

---

## 第五阶段: 用户故事 3 - 关键词搜索评论 (优先级: P2)

**目标**: 搜索框输入关键词后实时过滤评论，匹配文本高亮显示，与筛选条件交集生效

**独立测试**: 在搜索框中输入「早餐」，列表仅显示包含「早餐」的评论，
匹配词高亮，同时可叠加筛选条件

### 用户故事 3 实现

- [ ] T023 [US3] 创建 `components/SearchBar.tsx`：搜索框客户端组件，防抖 300ms 后更新 URL 的 q 参数，显示清除按钮（有输入时）；搜索框占位文字「搜索评论内容…」
- [ ] T024 [US3] 创建 `lib/highlight.ts`：`highlightText(text: string, keyword: string): string` 函数，将匹配到的关键词包裹 `<mark>` 标签，返回安全的 HTML 字符串（避免 XSS）
- [ ] T025 [US3] 更新 `components/ReviewCard.tsx`：接受可选 `keyword` 属性，当有关键词时调用 `highlightText` 高亮 comment 字段中的匹配文本，使用 `dangerouslySetInnerHTML` 渲染（仅对已安全处理的字符串）
- [ ] T026 [US3] 更新 `app/page.tsx`：将 SearchBar 加入页面，从 URL 读取 q 参数，传入 ReviewCard 用于高亮；更新统计文案在有搜索词时显示「搜索"XXX"共 N 条结果」

**检查点**: 用户故事 1 + 2 + 3 独立可用 — 搜索、筛选、浏览均正常工作

---

## 第六阶段: 用户故事 4 - 查看评论图片 (优先级: P3)

**目标**: 评论卡片展示图片缩略图（最多5张），点击打开灯箱浏览大图，支持左右切换

**独立测试**: 找到含图片的评论卡片，缩略图正常显示，点击后弹出灯箱，
左右箭头可切换图片，点击遮罩或 ESC 键关闭

### 用户故事 4 实现

- [ ] T027 [US4] 创建 `components/ImageLightbox.tsx`：灯箱组件，接受 `images: string[]`、`initialIndex: number`、`onClose: () => void` 属性，覆盖全屏显示大图，提供左右切换按钮（首/末张时禁用），点击遮罩区域或 ESC 键关闭，图片加载失败时显示占位提示「图片加载失败」
- [ ] T028 [US4] 更新 `components/ReviewCard.tsx`：在卡片底部添加图片缩略图区域，最多显示5张（150×150 CDN 缩略图），超出时显示「+N」气泡，点击任意缩略图打开 ImageLightbox 并定位到对应索引；图片使用 `loading="lazy"` 懒加载；无图片的评论不渲染图片区域

**检查点**: 所有用户故事独立可用 — 完整功能闭环

---

## 最终阶段: 润色与跨切面优化

**目标**: UI 美化、响应式适配、错误处理、代码清理

- [ ] T029 [P] 应用 frontend-design 技能规范完善整体 UI：统一色彩方案（主色调、标签彩色体系、星级颜色）、卡片阴影与圆角、间距节奏；确保视觉风格一致
- [ ] T030 [P] 完善移动端响应式布局：FilterPanel 在移动端改为顶部折叠抽屉（`<details>` 或状态控制），卡片列表单列显示，分页按钮触摸友好（最小44px）
- [ ] T031 [P] 添加加载状态：页面数据加载时显示骨架屏或 loading 指示器（使用 Next.js `loading.tsx` 或 Suspense），防止内容闪烁
- [ ] T032 [P] 统一错误处理：API 请求失败时显示中文错误提示和重试按钮，使用 `app/error.tsx` 捕获渲染错误
- [ ] T033 根据 quickstart.md 的验证清单逐项手动验证：评论列表、筛选、搜索、图片、排序、分页、移动端布局全部通过
- [ ] T034 [P] 代码整理：运行 `npm run lint` 修复所有 ESLint 警告，运行 `npm run build` 确认生产构建成功

---

## 依赖关系与执行顺序

### 阶段依赖

- **第一阶段（初始化）**: 无依赖，立即开始
- **第二阶段（基础设施）**: 依赖第一阶段完成 — **阻塞所有用户故事**
- **第三阶段（US1）**: 依赖第二阶段完成
- **第四阶段（US2）**: 依赖第二阶段完成（可与 US1 并行）
- **第五阶段（US3）**: 依赖第二阶段完成（可与 US1/US2 并行）
- **第六阶段（US4）**: 依赖 T016（ReviewCard 初版）完成
- **最终阶段**: 依赖所有用户故事完成

### 用户故事依赖

- **US1（P1）**: 第二阶段完成后即可开始 — 无其他依赖
- **US2（P2）**: 第二阶段完成后即可开始 — 依赖 US1 的 `app/page.tsx` 布局
- **US3（P2）**: 第二阶段完成后即可开始 — 依赖 US1 的 `app/page.tsx` 和 ReviewCard
- **US4（P3）**: 依赖 T016（ReviewCard）完成

### 阶段内并行任务

```bash
# 第二阶段并行示例（T006 完成后）：
T007 lib/types.ts          + T008 lib/constants.ts      # 同时进行
T012 api/comments/route.ts + T013 api/comments/filters  # T009 完成后同时进行

# 第三至六阶段并行示例：
T016 ReviewCard.tsx + T017 SortSelector.tsx + T018 Pagination.tsx  # 同时进行

# 最终阶段并行示例：
T029 UI优化 + T030 移动端 + T031 加载状态 + T032 错误处理  # 同时进行
```

---

## 实现策略

### MVP 优先（仅用户故事 1）

1. 完成第一阶段：初始化
2. 完成第二阶段：基础设施（T006–T015）
3. 完成第三阶段：用户故事 1（T016–T020）
4. **停下验证**：评论列表可浏览、可翻页、可排序
5. 可独立部署展示

### 递增交付

1. 完成初始化 + 基础设施 → 基础就绪
2. 添加 US1（评论列表）→ 独立验证 → 部署/演示（MVP）
3. 添加 US2（筛选）→ 独立验证 → 部署/演示
4. 添加 US3（搜索）→ 独立验证 → 部署/演示
5. 添加 US4（图片）→ 独立验证 → 最终润色

---

## 备注

- [P] 任务 = 不同文件，无依赖，可并行
- [USN] 标签将任务与用户故事关联
- 数据导入（T010–T011）是关键路径，必须在 US1 实现前完成
- 所有用户界面文案使用简体中文
- InsForge SDK 密钥通过环境变量注入，禁止硬编码
- 每完成一个用户故事，提交一次 Git commit
