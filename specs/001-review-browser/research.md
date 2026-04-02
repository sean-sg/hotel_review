# 研究报告: 酒店评论浏览网页

## 1. Next.js + InsForge 集成方案

**决策**: 使用 Next.js App Router + API Routes 作为 BFF 层，服务端调用 InsForge SDK 查询数据库。

**理由**:
- Next.js API Routes 天然支持服务端执行，可安全调用 InsForge SDK（不暴露密钥到客户端）
- App Router 的 Server Components 支持服务端数据获取，首屏渲染性能好
- InsForge SDK（@insforge/sdk）提供 TypeScript 类型安全的数据库查询接口

**备选方案**:
- 纯客户端调用 InsForge → 放弃：需暴露 API 密钥，安全风险
- 独立后端服务 → 放弃：过度工程化，违反简洁实用原则

## 2. 数据库表设计

**决策**: 单表 `comments`，包含 CSV 原始字段 + 4 个派生字段（category1/2/3、star）。

**理由**:
- 单表查询性能充足（~3832 条记录）
- 派生字段（category1/2/3）允许直接 WHERE 查询，无需 JSON 解析
- star 整数字段支持高效的评分筛选

**备选方案**:
- 多表关联（评论表 + 分类表）→ 放弃：数据量小，JOIN 增加复杂度无收益
- 仅用 JSON 字段查询分类 → 放弃：InsForge 的 JSON 查询能力有限，拆分字段更可靠

## 3. 前端搜索与筛选策略

**决策**: 搜索和筛选均通过 API 查询 InsForge 数据库，支持服务端分页。

**理由**:
- 服务端分页避免一次加载全量数据（3800+ 条）
- InsForge 数据库原生支持 LIKE 查询、ORDER BY、LIMIT/OFFSET
- 筛选条件通过 URL 查询参数传递，支持分享和书签

**备选方案**:
- 前端全量加载 + 客户端筛选 → 放弃：数据量较大，首屏加载慢，且不支持未来扩充

## 4. 图片展示方案

**决策**: 缩略图直接使用 CSV 中的携程 CDN 链接（150x150），大图通过修改 URL 参数获取。

**理由**:
- 携程 CDN 图片 URL 有规律：`_R_150_150_R5_Q70_D.jpg` 中的 150 可替换为更大尺寸
- 移除尺寸后缀可获取原图
- 无需额外图片处理服务

**备选方案**:
- 将图片下载到 InsForge Storage → 放弃：增加存储成本和导入复杂度，携程 CDN 已够用

## 5. UI 框架选择

**决策**: Tailwind CSS 作为样式方案，遵循 frontend-design 技能规范。

**理由**:
- Tailwind CSS 是 Next.js 官方推荐的样式方案，零额外配置
- 工具类优先的方式减少自定义 CSS 文件，符合简洁实用原则
- frontend-design 技能规范提供设计指导，确保美观
- 响应式设计通过 Tailwind 断点类即可实现

**备选方案**:
- CSS Modules → 可行但需更多文件
- shadcn/ui → 可选用部分组件（如 Dialog 用于灯箱），但避免全量引入
