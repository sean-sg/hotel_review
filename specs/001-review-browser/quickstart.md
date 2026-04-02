# 快速开始: 酒店评论浏览网页

## 前置条件

- Node.js 18+
- InsForge 账号已配置（MCP / Skill 已连接）
- Git

## 1. 初始化项目

```bash
npx create-next-app@latest . --typescript --tailwind --app --src-dir=false
```

## 2. 安装依赖

```bash
npm install @insforge/sdk
```

## 3. 配置 InsForge

在项目根目录创建 `.env.local`：

```env
INSFORGE_PROJECT_URL=<你的项目URL>
INSFORGE_API_KEY=<你的API密钥>
```

## 4. 创建数据库表

使用 InsForge CLI 创建 `comments` 表（参见 data-model.md）。

## 5. 导入数据

```bash
npx ts-node scripts/import-data.ts
```

验证导入结果：通过 InsForge 控制台确认 comments 表有 ~3832 条记录。

## 6. 启动开发服务器

```bash
npm run dev
```

访问 http://localhost:3000 查看评论浏览页面。

## 7. 验证核心功能

- [ ] 首页显示评论卡片列表（按日期倒序）
- [ ] 筛选面板可按评分、房型、出行类型、分类筛选
- [ ] 搜索框输入关键词，结果高亮显示
- [ ] 评论图片缩略图可点击打开灯箱
- [ ] 排序切换（日期/评分/点赞数）正常工作
- [ ] 分页翻页正常
- [ ] 移动端布局正常
