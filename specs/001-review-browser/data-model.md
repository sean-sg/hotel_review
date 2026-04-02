# 数据模型: 酒店评论浏览网页

## 实体: comments（评论表）

InsForge 数据库表，存储从 `enriched_comments.csv` 导入的所有评论数据。

### 字段定义

| 字段名 | 类型 | 来源 | 说明 |
|--------|------|------|------|
| id | Integer (PK) | 自动生成 | 主键，自增 |
| comment | Text | CSV: comment | 评论正文 |
| images | JSON | CSV: images | 图片 URL 数组 |
| score | Float | CSV: score | 原始评分（如 4.8） |
| star | Integer | 派生 | score 取整映射至 1-5（Math.max(1, Math.min(5, Math.floor(score)))） |
| publish_date | Date | CSV: publish_date_dt | 发布日期（ISO 格式） |
| room_type | String | CSV: room_type | 房型（如「费尔蒙大床房」） |
| travel_type | String | CSV: travel_type | 出行类型（如「家庭亲子」） |
| useful_count | Integer | CSV: useful_count_num | 点赞数 |
| review_count | Integer | CSV: review_count_num | 评论者的评论总数 |
| comment_len | Integer | CSV: comment_len | 评论字数 |
| score_num | Float | CSV: score_num | 数值化评分 |
| review_count_log | Float | CSV: review_count_log | 评论数对数值 |
| useful_count_log | Float | CSV: useful_count_log | 点赞数对数值 |
| comment_len_log | Float | CSV: comment_len_log | 评论字数对数值 |
| bed_type | String | CSV: bed_type | 床型（如「套房」） |
| room_level | String | CSV: room_level | 房间等级（如「费尔蒙」） |
| quality_score | Integer | CSV: quality_score | 质量评分 |
| keep_for_analysis | Boolean | CSV: keep_for_analysis | 是否保留用于分析 |
| categories | JSON | CSV: categories | 分类标签数组（如 ["前台服务", "设施类"]） |
| category1 | String | 派生 | categories[0]，第一个分类小类 |
| category2 | String | 派生 | categories[1]，第二个分类小类（可为空） |
| category3 | String | 派生 | categories[2]，第三个分类小类（可为空） |
| category_summaries | JSON | CSV: category_summaries | 分类摘要对象 |
| reverse_queries | JSON | CSV: reverse_queries | 反向查询关键词数组 |
| cached_tokens | Integer | CSV: cached_tokens | 缓存 token 数 |

### 分类体系

小类到大类的映射关系（前端 constants.ts 维护）：

| 大类 | 小类 |
|------|------|
| 设施类 | 房间设施、公共设施、餐饮设施 |
| 服务类 | 前台服务、客房服务、退房/入住效率 |
| 位置类 | 交通便利性、周边配套、景观/朝向 |
| 价格类 | 性价比、价格合理性 |
| 体验类 | 整体满意度、安静程度、卫生状况 |

### 索引建议

- `publish_date` DESC — 默认排序
- `star` — 评分筛选
- `room_type` — 房型筛选
- `travel_type` — 出行类型筛选
- `category1`, `category2`, `category3` — 分类筛选
- `comment` — 全文搜索（如 InsForge 支持）

### 数据导入规则

1. CSV 第一列（无名列）为原始行号，导入时忽略
2. `publish_date` 使用 `publish_date_dt` 字段（ISO 日期格式）
3. `images`、`categories`、`category_summaries`、`reverse_queries` 解析为 JSON
4. `star` = Math.max(1, Math.min(5, Math.floor(score)))
5. `category1/2/3` 从 categories 数组按索引提取，不足部分填 null
6. `useful_count` 和 `review_count` 使用 `_num` 后缀的数值字段
