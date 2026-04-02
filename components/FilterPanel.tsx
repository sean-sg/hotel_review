'use client'

import type { FilterOptions } from '@/lib/types'
import { CATEGORY_COLORS } from '@/lib/constants'

interface FilterPanelProps {
  filters: FilterOptions
  activeStars: number[]
  activeRoomType: string
  activeTravelType: string
  activeCategory: string
  onStarToggle: (star: number) => void
  onRoomTypeChange: (value: string) => void
  onTravelTypeChange: (value: string) => void
  onCategoryChange: (value: string) => void
  onClearAll: () => void
}

export default function FilterPanel({
  filters,
  activeStars,
  activeRoomType,
  activeTravelType,
  activeCategory,
  onStarToggle,
  onRoomTypeChange,
  onTravelTypeChange,
  onCategoryChange,
  onClearAll,
}: FilterPanelProps) {
  const hasActiveFilters = activeStars.length > 0 || activeRoomType || activeTravelType || activeCategory

  return (
    <aside className="w-60 shrink-0 space-y-5">
      {/* Star filter */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-sm p-4">
        <h3 className="text-sm font-semibold text-gray-700 mb-3">星级</h3>
        <div className="flex flex-col gap-1.5">
          {filters.starRange.slice().reverse().map((s) => (
            <button
              key={s}
              onClick={() => onStarToggle(s)}
              className={`flex items-center gap-2 px-2 py-1.5 rounded-lg text-sm transition-colors cursor-pointer ${
                activeStars.includes(s)
                  ? 'bg-amber-50 text-amber-700 font-medium'
                  : 'text-gray-600 hover:bg-gray-50'
              }`}
            >
              <span className="text-amber-400">{'★'.repeat(s)}</span>
              <span className="text-gray-300">{'★'.repeat(5 - s)}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Room type */}
      {filters.roomTypes.length > 0 && (
        <div className="bg-white rounded-2xl border border-gray-100 shadow-sm p-4">
          <h3 className="text-sm font-semibold text-gray-700 mb-3">房型</h3>
          <div className="flex flex-col gap-1 max-h-48 overflow-y-auto">
            <button
              onClick={() => onRoomTypeChange('')}
              className={`text-left px-2 py-1.5 rounded-lg text-sm transition-colors cursor-pointer ${
                !activeRoomType ? 'bg-indigo-50 text-indigo-700 font-medium' : 'text-gray-600 hover:bg-gray-50'
              }`}
            >
              全部
            </button>
            {filters.roomTypes.map((rt) => (
              <button
                key={rt}
                onClick={() => onRoomTypeChange(activeRoomType === rt ? '' : rt)}
                className={`text-left px-2 py-1.5 rounded-lg text-sm whitespace-normal break-words transition-colors cursor-pointer ${
                  activeRoomType === rt
                    ? 'bg-indigo-50 text-indigo-700 font-medium'
                    : 'text-gray-600 hover:bg-gray-50'
                }`}
              >
                {rt}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Travel type */}
      {filters.travelTypes.length > 0 && (
        <div className="bg-white rounded-2xl border border-gray-100 shadow-sm p-4">
          <h3 className="text-sm font-semibold text-gray-700 mb-3">出行类型</h3>
          <div className="flex flex-col gap-1">
            <button
              onClick={() => onTravelTypeChange('')}
              className={`text-left px-2 py-1.5 rounded-lg text-sm transition-colors cursor-pointer ${
                !activeTravelType ? 'bg-indigo-50 text-indigo-700 font-medium' : 'text-gray-600 hover:bg-gray-50'
              }`}
            >
              全部
            </button>
            {filters.travelTypes.map((tt) => (
              <button
                key={tt}
                onClick={() => onTravelTypeChange(activeTravelType === tt ? '' : tt)}
                className={`text-left px-2 py-1.5 rounded-lg text-sm transition-colors cursor-pointer ${
                  activeTravelType === tt
                    ? 'bg-indigo-50 text-indigo-700 font-medium'
                    : 'text-gray-600 hover:bg-gray-50'
                }`}
              >
                {tt}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Category */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-sm p-4">
        <h3 className="text-sm font-semibold text-gray-700 mb-3">评价类别</h3>
        <div className="space-y-3">
          {Object.entries(filters.categories).map(([group, subs]) => (
            <div key={group}>
              <p className="text-xs font-medium text-gray-400 mb-1.5">{group}</p>
              <div className="flex flex-wrap gap-1">
                {subs.map((sub) => {
                  const colorClass = CATEGORY_COLORS[group] ?? CATEGORY_COLORS['默认']
                  const isActive = activeCategory === sub
                  return (
                    <button
                      key={sub}
                      onClick={() => onCategoryChange(isActive ? '' : sub)}
                      className={`text-xs px-2 py-0.5 rounded-full transition-all cursor-pointer ${
                        isActive
                          ? colorClass + ' ring-2 ring-offset-1 ring-current'
                          : 'bg-gray-100 text-gray-500 hover:bg-gray-200'
                      }`}
                    >
                      {sub}
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Clear all */}
      {hasActiveFilters && (
        <button
          onClick={onClearAll}
          className="w-full py-2 text-sm text-gray-500 hover:text-red-500 border border-gray-200 rounded-xl hover:border-red-200 transition-colors cursor-pointer"
        >
          清除所有筛选
        </button>
      )}
    </aside>
  )
}
