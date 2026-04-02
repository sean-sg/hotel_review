'use client'

import { SORT_OPTIONS } from '@/lib/constants'

interface SortSelectorProps {
  current: string
  onChange: (value: string) => void
}

export default function SortSelector({ current, onChange }: SortSelectorProps) {
  return (
    <div className="flex items-center gap-1.5 flex-wrap">
      <span className="text-xs text-gray-400">排序：</span>
      {SORT_OPTIONS.map((opt) => (
        <button
          key={opt.value}
          onClick={() => onChange(opt.value)}
          className={`text-xs px-3 py-1.5 rounded-lg transition-colors cursor-pointer ${
            current === opt.value
              ? 'bg-indigo-600 text-white font-medium'
              : 'bg-white text-gray-600 border border-gray-200 hover:border-indigo-300 hover:text-indigo-600'
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  )
}
