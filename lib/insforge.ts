// InsForge 数据库查询封装

import { createClient } from '@insforge/sdk'
import type { Comment, CommentsResponse, CommentQuery, FilterOptions } from './types'
import { PAGE_SIZE, CATEGORY_MAP } from './constants'

function getClient() {
  const baseUrl = process.env.INSFORGE_PROJECT_URL
  const anonKey = process.env.INSFORGE_API_KEY
  if (!baseUrl || !anonKey) {
    throw new Error('缺少 InsForge 环境变量：INSFORGE_PROJECT_URL 或 INSFORGE_API_KEY')
  }
  return createClient({ baseUrl, anonKey })
}

export async function queryComments(query: CommentQuery): Promise<CommentsResponse> {
  const insforge = getClient()
  const {
    page = 1,
    pageSize = PAGE_SIZE,
    sort = 'date_desc',
    q,
    star,
    roomType,
    travelType,
    category,
  } = query

  const offset = (page - 1) * pageSize

  // 排序字段映射
  const sortMap: Record<string, { column: string; ascending: boolean }> = {
    date_desc: { column: 'publish_date', ascending: false },
    date_asc: { column: 'publish_date', ascending: true },
    score_desc: { column: 'score', ascending: false },
    useful_desc: { column: 'useful_count', ascending: false },
  }
  const { column: sortCol, ascending } = sortMap[sort] ?? sortMap['date_desc']

  let dbQuery = insforge.database.from('comments').select('*', { count: 'exact' })

  // 关键词搜索
  if (q && q.trim()) {
    dbQuery = dbQuery.ilike('comment', `%${q.trim()}%`)
  }

  // 星级筛选
  if (star) {
    const stars = star.split(',').map(Number).filter((n) => n >= 1 && n <= 5)
    if (stars.length > 0) {
      dbQuery = dbQuery.in('star', stars)
    }
  }

  // 房型筛选
  if (roomType) {
    dbQuery = dbQuery.eq('room_type', roomType)
  }

  // 出行类型筛选
  if (travelType) {
    dbQuery = dbQuery.eq('travel_type', travelType)
  }

  // 分类小类筛选（匹配 category1/2/3 任意一个）
  if (category) {
    dbQuery = dbQuery.or(
      `category1.eq.${category},category2.eq.${category},category3.eq.${category}`
    )
  }

  const { data, count, error } = await dbQuery
    .order(sortCol, { ascending })
    .range(offset, offset + pageSize - 1)

  if (error) throw new Error(`数据库查询失败：${error.message}`)

  const total = count ?? 0
  return {
    data: (data ?? []) as Comment[],
    pagination: {
      page,
      pageSize,
      total,
      totalPages: Math.ceil(total / pageSize),
    },
  }
}

export async function getFilterOptions(): Promise<FilterOptions> {
  const insforge = getClient()

  // 并行获取去重的房型和出行类型
  const [roomTypesRes, travelTypesRes] = await Promise.all([
    insforge.database.from('comments').select('room_type').not('room_type', 'is', null),
    insforge.database.from('comments').select('travel_type').not('travel_type', 'is', null),
  ])

  const roomTypes = [
    ...new Set(
      (roomTypesRes.data ?? []).map((r: { room_type: string }) => r.room_type).filter(Boolean)
    ),
  ].sort() as string[]

  const travelTypes = [
    ...new Set(
      (travelTypesRes.data ?? []).map((r: { travel_type: string }) => r.travel_type).filter(Boolean)
    ),
  ].sort() as string[]

  return {
    roomTypes,
    travelTypes,
    categories: CATEGORY_MAP,
    starRange: [1, 2, 3, 4, 5],
  }
}
