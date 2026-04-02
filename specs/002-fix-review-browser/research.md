# Research: 评论浏览器修复与优化

**Feature**: 002-fix-review-browser | **Date**: 2026-04-02

## R1: 客户端数据获取模式 vs Server Component

**Decision**: 将主页数据获取从 async Server Component 改为客户端 `fetch()` 调用已有 API 路由。

**Rationale**:
- 当前架构中，每次 URL 参数变化都触发 Next.js Server Component 的完整服务端渲染（~500ms+），这是性能和交互问题的根因。
- 已有 `/api/comments` 和 `/api/comments/filters` 两个 API Route，数据接口完备，无需新建后端逻辑。
- 客户端数据获取通过 React state 驱动，筛选/排序/翻页操作仅发起 API 请求，不触发页面导航，响应速度取决于 API 延迟（~100-200ms），远优于当前。
- 加载状态可通过 React state 精确控制（保留旧内容 + 顶部加载指示条）。

**Alternatives considered**:
- Next.js `useTransition` + Server Component streaming：仍需服务端渲染往返，虽改善感知但本质延迟未消除，且实现更复杂。
- SWR / React Query：引入额外依赖，违反宪法 VI（简洁实用），原生 `fetch` + `useEffect` 足够简单。
- `router.push()` + `loading.tsx`：Next.js 内置加载状态，但仍走 SSR 路径，延迟不变。

## R2: 组件状态驱动方式

**Decision**: FilterPanel、SortSelector、SearchBar、Pagination 改为通过 props 回调驱动，由父容器 `ReviewContainer` 统一管理查询状态。

**Rationale**:
- 当前各组件直接使用 `useSearchParams()` + `router.push()` 修改 URL，这触发 Server Component 重新渲染。
- 改为 props 回调模式后，父组件持有查询 state，子组件通过回调通知变更，父组件更新 state 并发起 API 请求。
- 同时通过 `window.history.replaceState` 保持 URL 同步（用于分享/书签），但不触发 Next.js 导航。

**Alternatives considered**:
- 保持 URL 驱动但使用 `useRouter().replace()`：仍会触发 RSC 渲染，问题不解决。
- 使用 zustand/jotai 等状态管理库：过度引入，违反宪法 VI。

## R3: 房型文字截断修复

**Decision**: 移除 `truncate` CSS 类，改用 `whitespace-normal break-words` 允许自动换行。

**Rationale**:
- 根因已确认：`FilterPanel.tsx:85` 的 `truncate` 类强制单行并隐藏溢出文字。
- 房型名称最长约20个汉字（如"费尔蒙家庭联通房-2间大床房"），在 `w-60`（240px）侧边栏中换行后最多2行，不影响布局。
- 无需 tooltip 或 ellipsis，直接显示完整文字最简单直观。

**Alternatives considered**:
- 保留 truncate + hover tooltip：增加交互复杂度，且移动端 hover 不可用。
- 增加侧边栏宽度：影响主内容区布局，不值得为此调整。

## R4: 加载状态实现

**Decision**: 使用顶部固定位置的细长进度条指示加载状态，保留旧内容不变。

**Rationale**:
- 用户在澄清阶段确认选择方案 B（保留旧内容 + 顶部加载指示条）。
- 实现简单：一个 `loading` state 控制顶部 2px 高度的 indigo 色动画条。
- 不需要引入额外动画库，CSS animation 足够。

**Alternatives considered**:
- 骨架屏：用户已拒绝（选项 A），且实现更复杂。
- 半透明遮罩 + spinner：用户已拒绝（选项 C）。
