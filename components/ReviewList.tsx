'use client'

import { useState } from 'react'
import type { Comment } from '@/lib/types'
import ReviewCard from './ReviewCard'
import ImageLightbox from './ImageLightbox'

interface ReviewListProps {
  comments: Comment[]
  keyword?: string
}

export default function ReviewList({ comments, keyword }: ReviewListProps) {
  const [lightbox, setLightbox] = useState<{ images: string[]; index: number } | null>(null)

  return (
    <>
      <div className="space-y-4">
        {comments.map((c) => (
          <ReviewCard
            key={c.id}
            comment={c}
            keyword={keyword}
            onImageClick={(images, index) => setLightbox({ images, index })}
          />
        ))}
      </div>

      {lightbox && (
        <ImageLightbox
          images={lightbox.images}
          initialIndex={lightbox.index}
          onClose={() => setLightbox(null)}
        />
      )}
    </>
  )
}
