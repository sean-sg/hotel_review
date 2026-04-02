import { NextRequest, NextResponse } from 'next/server'
import { queryComments } from '@/lib/insforge'
import type { CommentQuery, SortOption } from '@/lib/types'

export async function GET(request: NextRequest) {
  const { searchParams } = request.nextUrl

  const query: CommentQuery = {
    page: parseInt(searchParams.get('page') ?? '1'),
    pageSize: parseInt(searchParams.get('pageSize') ?? '20'),
    sort: (searchParams.get('sort') ?? 'date_desc') as SortOption,
    q: searchParams.get('q') ?? undefined,
    star: searchParams.get('star') ?? undefined,
    roomType: searchParams.get('roomType') ?? undefined,
    travelType: searchParams.get('travelType') ?? undefined,
    category: searchParams.get('category') ?? undefined,
  }

  try {
    const result = await queryComments(query)
    return NextResponse.json(result)
  } catch (err) {
    const message = err instanceof Error ? err.message : '服务器错误'
    return NextResponse.json({ error: message }, { status: 500 })
  }
}
