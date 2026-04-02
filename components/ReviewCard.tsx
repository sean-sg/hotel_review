'use client'

import { useState } from 'react'
import type { Comment } from '@/lib/types'
import { SUB_TO_GROUP, CATEGORY_COLORS } from '@/lib/constants'
import { splitHighlight } from '@/lib/highlight'

interface ReviewCardProps {
  comment: Comment
  keyword?: string
  onImageClick: (images: string[], index: number) => void
}

function StarRating({ star }: { star: number | null }) {
  if (!star) return null
  return (
    <div className="flex items-center gap-0.5">
      {Array.from({ length: 5 }).map((_, i) => (
        <span
          key={i}
          className={`text-base ${i < star ? 'text-amber-400' : 'text-gray-200'}`}
        >
          ★
        </span>
      ))}
      <span className="ml-1 text-sm font-medium text-amber-600">{star}.0</span>
    </div>
  )
}

function HighlightedText({ text, keyword }: { text: string; keyword?: string }) {
  if (!keyword) return <span>{text}</span>
  const parts = splitHighlight(text, keyword)
  return (
    <>
      {parts.map((part, i) =>
        part.highlight ? <mark key={i}>{part.text}</mark> : <span key={i}>{part.text}</span>
      )}
    </>
  )
}

export default function ReviewCard({ comment, keyword, onImageClick }: ReviewCardProps) {
  const [expanded, setExpanded] = useState(false)
  const [showSummaries, setShowSummaries] = useState(false)

  const text = comment.comment ?? ''
  const isLong = text.length > 200
  const displayText = isLong && !expanded ? text.slice(0, 200) + '…' : text

  const categories = comment.categories ?? []
  const images = ((comment.images as string[] | null) ?? []).filter(
    (url) => !url.includes('play-icon') && !url.includes('/icon')
  )

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-5 hover:shadow-md transition-shadow duration-200">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex flex-col gap-1">
          <StarRating star={comment.star} />
          {comment.score && (
            <span className="text-xs text-gray-400">综合评分 {comment.score.toFixed(1)}</span>
          )}
        </div>
        <div className="text-right shrink-0">
          {comment.publish_date && (
            <p className="text-xs text-gray-400">
              {new Date(comment.publish_date).toLocaleDateString('zh-CN', {
                year: 'numeric',
                month: 'long',
                day: 'numeric',
              })}
            </p>
          )}
          {comment.room_type && (
            <p className="text-xs text-gray-500 mt-0.5 max-w-[140px] truncate text-right">
              {comment.room_type}
            </p>
          )}
          {comment.travel_type && (
            <p className="text-xs text-indigo-400 mt-0.5">{comment.travel_type}</p>
          )}
        </div>
      </div>

      {/* Comment text */}
      {text && (
        <div className="mb-3">
          <p className="text-sm text-gray-700 leading-relaxed">
            <HighlightedText text={displayText} keyword={keyword} />
          </p>
          {isLong && (
            <button
              onClick={() => setExpanded(!expanded)}
              className="mt-1 text-xs text-indigo-500 hover:text-indigo-700 cursor-pointer"
            >
              {expanded ? '收起' : '展开全文'}
            </button>
          )}
        </div>
      )}

      {/* Images */}
      {images.length > 0 && (
        <div className="flex gap-2 flex-wrap mb-3">
          {images.slice(0, 6).map((url, idx) => (
            <button
              key={idx}
              onClick={() => onImageClick(images, idx)}
              className="w-16 h-16 rounded-lg overflow-hidden border border-gray-100 hover:opacity-90 transition-opacity cursor-pointer"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={url} alt={`评论图片 ${idx + 1}`} className="w-full h-full object-cover" />
            </button>
          ))}
          {images.length > 6 && (
            <button
              onClick={() => onImageClick(images, 6)}
              className="w-16 h-16 rounded-lg border border-gray-100 bg-gray-50 flex items-center justify-center text-xs text-gray-400 hover:bg-gray-100 cursor-pointer"
            >
              +{images.length - 6}
            </button>
          )}
        </div>
      )}

      {/* Category tags */}
      {categories.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-2">
          {categories.map((cat) => {
            const group = SUB_TO_GROUP[cat] ?? '默认'
            const colorClass = CATEGORY_COLORS[group] ?? CATEGORY_COLORS['默认']
            return (
              <span key={cat} className={`text-xs px-2 py-0.5 rounded-full font-medium ${colorClass}`}>
                {cat}
              </span>
            )
          })}
          {comment.category_summaries && comment.category_summaries.length > 0 && (
            <button
              onClick={() => setShowSummaries(!showSummaries)}
              className="text-xs px-2 py-0.5 rounded-full bg-gray-100 text-gray-500 hover:bg-gray-200 cursor-pointer"
            >
              {showSummaries ? '隐藏摘要' : 'AI 摘要'}
            </button>
          )}
        </div>
      )}

      {/* Category summaries */}
      {showSummaries && comment.category_summaries && (
        <div className="mt-2 p-3 bg-gray-50 rounded-xl text-xs text-gray-600 space-y-1.5">
          {(comment.category_summaries as Record<string, string>[]).map((summary, i) =>
            Object.entries(summary).map(([key, val]) => (
              <div key={`${i}-${key}`}>
                <span className="font-medium text-gray-700">{key}：</span>
                {val}
              </div>
            ))
          )}
        </div>
      )}

      {/* Footer stats */}
      <div className="flex items-center gap-3 mt-3 pt-3 border-t border-gray-50 text-xs text-gray-400">
        {comment.useful_count != null && (
          <span>👍 {comment.useful_count} 人觉得有用</span>
        )}
        {comment.review_count != null && (
          <span>已写 {comment.review_count} 条评论</span>
        )}
      </div>
    </div>
  )
}
