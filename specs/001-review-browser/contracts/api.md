# API 接口契约: 酒店评论浏览网页

## GET /api/comments

查询评论列表，支持分页、筛选、搜索和排序。

### 请求参数（Query String）

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | Integer | 否 | 1 | 页码，从 1 开始 |
| pageSize | Integer | 否 | 20 | 每页数量，最大 50 |
| sort | String | 否 | "date_desc" | 排序方式：date_desc / date_asc / score_desc / useful_desc |
| q | String | 否 | - | 搜索关键词，匹配 comment 字段 |
| star | String | 否 | - | 评分筛选，逗号分隔（如 "4,5" 表示 4 星和 5 星） |
| roomType | String | 否 | - | 房型筛选，精确匹配 |
| travelType | String | 否 | - | 出行类型筛选，精确匹配 |
| category | String | 否 | - | 分类小类筛选，匹配 category1/2/3 任意一个 |

### 响应格式

```json
{
  "data": [
    {
      "id": 1,
      "comment": "到上海出差多次就没住过和平饭店...",
      "images": ["https://dimg04.c-ctrip.com/..."],
      "score": 5.0,
      "star": 5,
      "publish_date": "2025-03-28",
      "room_type": "费尔蒙大床房",
      "travel_type": "家庭亲子",
      "useful_count": 2,
      "review_count": 2,
      "bed_type": "套房",
      "room_level": "费尔蒙",
      "quality_score": 9,
      "categories": ["前台服务", "设施类", "体验类"],
      "category1": "前台服务",
      "category2": "设施类",
      "category3": "体验类",
      "category_summaries": [
        {
          "前台服务": "前台服务人员非常热情地接待并送至房间"
        }
      ],
      "reverse_queries": ["上海老牌豪华酒店 前台服务好"]
    }
  ],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "total": 3832,
    "totalPages": 192
  }
}
```

### 错误响应

```json
{
  "error": "参数错误：page 必须为正整数",
  "code": "INVALID_PARAMS"
}
```

HTTP 状态码：
- 200: 成功
- 400: 参数错误
- 500: 服务端错误

## GET /api/comments/filters

获取所有可用的筛选选项（从数据中动态提取）。

### 响应格式

```json
{
  "roomTypes": ["费尔蒙大床房", "费尔蒙套房", "豪华市景大床房", "费尔蒙双床房"],
  "travelTypes": ["家庭亲子", "情侣出游", "独自旅行", "朋友出游", "商务出差"],
  "categories": {
    "设施类": ["房间设施", "公共设施", "餐饮设施"],
    "服务类": ["前台服务", "客房服务", "退房/入住效率"],
    "位置类": ["交通便利性", "周边配套", "景观/朝向"],
    "价格类": ["性价比", "价格合理性"],
    "体验类": ["整体满意度", "安静程度", "卫生状况"]
  },
  "starRange": [1, 2, 3, 4, 5]
}
```
