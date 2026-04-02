// 分类体系：大类 → 小类映射
export const CATEGORY_MAP: Record<string, string[]> = {
  设施类: ['房间设施', '公共设施', '餐饮设施'],
  服务类: ['前台服务', '客房服务', '退房/入住效率'],
  位置类: ['交通便利性', '周边配套', '景观/朝向'],
  价格类: ['性价比', '价格合理性'],
  体验类: ['整体满意度', '安静程度', '卫生状况'],
}

// 所有大类名称
export const CATEGORY_GROUPS = Object.keys(CATEGORY_MAP)

// 小类 → 大类反向映射
export const SUB_TO_GROUP: Record<string, string> = Object.entries(CATEGORY_MAP).reduce(
  (acc, [group, subs]) => {
    subs.forEach((sub) => { acc[sub] = group })
    return acc
  },
  {} as Record<string, string>
)

export const PAGE_SIZE = 20

export const SORT_OPTIONS = [
  { value: 'date_desc', label: '最新' },
  { value: 'date_asc', label: '最早' },
  { value: 'score_desc', label: '评分最高' },
  { value: 'useful_desc', label: '最多点赞' },
] as const

// 分类标签颜色映射（大类）
export const CATEGORY_COLORS: Record<string, string> = {
  设施类: 'bg-blue-100 text-blue-800',
  服务类: 'bg-green-100 text-green-800',
  位置类: 'bg-purple-100 text-purple-800',
  价格类: 'bg-orange-100 text-orange-800',
  体验类: 'bg-rose-100 text-rose-800',
  默认: 'bg-gray-100 text-gray-700',
}
