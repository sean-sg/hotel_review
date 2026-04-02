// 评论数据类型定义

export interface Comment {
  id: number
  comment: string | null
  images: string[] | null
  score: number | null
  star: number | null
  publish_date: string | null
  room_type: string | null
  travel_type: string | null
  useful_count: number | null
  review_count: number | null
  comment_len: number | null
  score_num: number | null
  review_count_log: number | null
  useful_count_log: number | null
  comment_len_log: number | null
  bed_type: string | null
  room_level: string | null
  quality_score: number | null
  keep_for_analysis: boolean | null
  categories: string[] | null
  category1: string | null
  category2: string | null
  category3: string | null
  category_summaries: Record<string, string>[] | null
  reverse_queries: string[] | null
  cached_tokens: number | null
}

export interface Pagination {
  page: number
  pageSize: number
  total: number
  totalPages: number
}

export interface CommentsResponse {
  data: Comment[]
  pagination: Pagination
}

export interface FilterOptions {
  roomTypes: string[]
  travelTypes: string[]
  categories: Record<string, string[]>
  starRange: number[]
}

export type SortOption = 'date_desc' | 'date_asc' | 'score_desc' | 'useful_desc'

export interface CommentQuery {
  page?: number
  pageSize?: number
  sort?: SortOption
  q?: string
  star?: string        // 逗号分隔，如 "4,5"
  roomType?: string
  travelType?: string
  category?: string    // 分类小类名称
}
