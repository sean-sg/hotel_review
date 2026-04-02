import ReviewContainer from '@/components/ReviewContainer'

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="bg-white border-b border-gray-100 shadow-sm sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <h1 className="text-xl font-bold text-gray-800">🏨 上海和平饭店住客评论</h1>
        </div>
      </header>

      {/* Main content */}
      <ReviewContainer />
    </div>
  )
}
