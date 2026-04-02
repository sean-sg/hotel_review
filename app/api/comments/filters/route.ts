import { NextResponse } from 'next/server'
import { getFilterOptions } from '@/lib/insforge'

export async function GET() {
  try {
    const filters = await getFilterOptions()
    return NextResponse.json(filters)
  } catch (err) {
    const message = err instanceof Error ? err.message : '服务器错误'
    return NextResponse.json({ error: message }, { status: 500 })
  }
}
