'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import type { Comment, Pagination as PaginationType, FilterOptions, SortOption } from '@/lib/types'
import FilterPanel from './FilterPanel'
import SearchBar from './SearchBar'
import SortSelector from './SortSelector'
import PaginationComponent from './Pagination'
import ReviewList from './ReviewList'
import EmptyState from './EmptyState'

interface QueryState {
  page: number
  sort: SortOption
  q: string
  star: string
  roomType: string
  travelType: string
  category: string
}

const defaultQuery: QueryState = {
  page: 1,
  sort: 'date_desc',
  q: '',
  star: '',
  roomType: '',
  travelType: '',
  category: '',
}

function queryToParams(query: QueryState): string {
  const params = new URLSearchParams()
  if (query.page > 1) params.set('page', String(query.page))
  if (query.sort !== 'date_desc') params.set('sort', query.sort)
  if (query.q) params.set('q', query.q)
  if (query.star) params.set('star', query.star)
  if (query.roomType) params.set('roomType', query.roomType)
  if (query.travelType) params.set('travelType', query.travelType)
  if (query.category) params.set('category', query.category)
  return params.toString()
}

function parseInitialQuery(): QueryState {
  if (typeof window === 'undefined') return defaultQuery
  const params = new URLSearchParams(window.location.search)
  return {
    page: parseInt(params.get('page') ?? '1'),
    sort: (params.get('sort') ?? 'date_desc') as SortOption,
    q: params.get('q') ?? '',
    star: params.get('star') ?? '',
    roomType: params.get('roomType') ?? '',
    travelType: params.get('travelType') ?? '',
    category: params.get('category') ?? '',
  }
}

export default function ReviewContainer() {
  const [query, setQuery] = useState<QueryState>(defaultQuery)
  const [comments, setComments] = useState<Comment[]>([])
  const [pagination, setPagination] = useState<PaginationType>({ page: 1, pageSize: 20, total: 0, totalPages: 0 })
  const [filters, setFilters] = useState<FilterOptions>({ roomTypes: [], travelTypes: [], categories: {}, starRange: [1, 2, 3, 4, 5] })
  const [loading, setLoading] = useState(true)
  const [filtersLoaded, setFiltersLoaded] = useState(false)
  const abortRef = useRef<AbortController | null>(null)

  // 初始化：从 URL 读取查询参数
  useEffect(() => {
    setQuery(parseInitialQuery())
  }, [])

  // 加载筛选选项（仅一次）
  useEffect(() => {
    fetch('/api/comments/filters')
      .then((r) => r.json())
      .then((data) => {
        setFilters(data)
        setFiltersLoaded(true)
      })
      .catch(() => setFiltersLoaded(true))
  }, [])

  // 数据获取
  const fetchComments = useCallback(async (q: QueryState) => {
    // 取消上一次请求
    if (abortRef.current) abortRef.current.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setLoading(true)
    try {
      const qs = new URLSearchParams()
      qs.set('page', String(q.page))
      qs.set('pageSize', '20')
      qs.set('sort', q.sort)
      if (q.q) qs.set('q', q.q)
      if (q.star) qs.set('star', q.star)
      if (q.roomType) qs.set('roomType', q.roomType)
      if (q.travelType) qs.set('travelType', q.travelType)
      if (q.category) qs.set('category', q.category)

      const res = await fetch(`/api/comments?${qs.toString()}`, { signal: controller.signal })
      const data = await res.json()
      setComments(data.data ?? [])
      setPagination(data.pagination ?? { page: 1, pageSize: 20, total: 0, totalPages: 0 })
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return
    } finally {
      setLoading(false)
    }
  }, [])

  // 查询变化时获取数据并同步 URL
  useEffect(() => {
    fetchComments(query)
    const qs = queryToParams(query)
    const url = qs ? `${window.location.pathname}?${qs}` : window.location.pathname
    window.history.replaceState(null, '', url)
  }, [query, fetchComments])

  // 更新查询的辅助函数（重置页码）
  const updateQuery = useCallback((updates: Partial<QueryState>) => {
    setQuery((prev) => ({ ...prev, ...updates, page: 'page' in updates ? updates.page! : 1 }))
  }, [])

  // 星级切换
  const handleStarToggle = useCallback(
    (s: number) => {
      const current = query.star ? query.star.split(',').map(Number) : []
      const next = current.includes(s) ? current.filter((x) => x !== s) : [...current, s]
      updateQuery({ star: next.length ? next.sort((a, b) => a - b).join(',') : '' })
    },
    [query.star, updateQuery]
  )

  const activeStars = query.star ? query.star.split(',').map(Number) : []

  return (
    <>
      {/* 顶部加载指示条 */}
      {loading && (
        <div className="fixed top-0 left-0 right-0 z-50 h-0.5 bg-indigo-100">
          <div className="h-full bg-indigo-500 animate-loading-bar" />
        </div>
      )}

      <div className="max-w-7xl mx-auto px-4 py-6 flex gap-6">
        {/* Sidebar */}
        {filtersLoaded && (
          <FilterPanel
            filters={filters}
            activeStars={activeStars}
            activeRoomType={query.roomType}
            activeTravelType={query.travelType}
            activeCategory={query.category}
            onStarToggle={handleStarToggle}
            onRoomTypeChange={(v) => updateQuery({ roomType: v })}
            onTravelTypeChange={(v) => updateQuery({ travelType: v })}
            onCategoryChange={(v) => updateQuery({ category: v })}
            onClearAll={() => updateQuery({ star: '', roomType: '', travelType: '', category: '', q: '' })}
          />
        )}

        {/* Reviews */}
        <main className="flex-1 min-w-0">
          {/* Toolbar */}
          <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
            <p className="text-sm text-gray-500">
              {query.q && (
                <>
                  关键词：<span className="font-medium text-gray-700">「{query.q}」</span>，{' '}
                </>
              )}
              共 <span className="font-semibold text-gray-800">{pagination.total}</span> 条结果
            </p>
            <SortSelector current={query.sort} onChange={(v) => updateQuery({ sort: v as SortOption })} />
          </div>

          <div className="mb-4">
            <SearchBar value={query.q} onChange={(v) => updateQuery({ q: v })} />
          </div>

          {comments.length === 0 && !loading ? (
            <EmptyState keyword={query.q || undefined} />
          ) : (
            <>
              <ReviewList comments={comments} keyword={query.q || undefined} />
              <PaginationComponent
                pagination={pagination}
                onPageChange={(p) => setQuery((prev) => ({ ...prev, page: p }))}
              />
            </>
          )}
        </main>
      </div>
    </>
  )
}
