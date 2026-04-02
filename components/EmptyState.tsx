export default function EmptyState({ keyword }: { keyword?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center">
      <div className="text-5xl mb-4">🔍</div>
      <h3 className="text-lg font-semibold text-gray-600 mb-2">没有找到匹配的评论</h3>
      {keyword ? (
        <p className="text-sm text-gray-400">
          没有包含「{keyword}」的评论，请尝试其他关键词
        </p>
      ) : (
        <p className="text-sm text-gray-400">请调整筛选条件后重试</p>
      )}
    </div>
  )
}
