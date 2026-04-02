/**
 * 数据导入脚本：将 enriched_comments.csv 导入 InsForge comments 表
 * 运行方式：npx ts-node scripts/import-data.ts
 */

import * as fs from 'fs'
import * as path from 'path'
import Papa from 'papaparse'
import { createClient } from '@insforge/sdk'

// 读取 .env.local 环境变量
function loadEnv() {
  const envPath = path.join(process.cwd(), '.env.local')
  if (fs.existsSync(envPath)) {
    const lines = fs.readFileSync(envPath, 'utf-8').split('\n')
    for (const line of lines) {
      const eqIdx = line.indexOf('=')
      if (eqIdx > 0) {
        const key = line.slice(0, eqIdx).trim()
        const val = line.slice(eqIdx + 1).trim()
        if (key) process.env[key] = val
      }
    }
  }
}

function parseJsonField(val: string): unknown {
  if (!val || val.trim() === '' || val.trim() === '[]' || val.trim() === '{}') return null
  try {
    return JSON.parse(val.replace(/""/g, '"'))
  } catch {
    return null
  }
}

function parseStar(score: string): number {
  const n = parseFloat(score)
  if (isNaN(n)) return 1
  return Math.max(1, Math.min(5, Math.floor(n)))
}

function parseCategories(val: string): string[] | null {
  const arr = parseJsonField(val)
  if (!Array.isArray(arr)) return null
  return arr as string[]
}

async function main() {
  loadEnv()

  const baseUrl = process.env.INSFORGE_PROJECT_URL
  const anonKey = process.env.INSFORGE_API_KEY
  if (!baseUrl || !anonKey) {
    console.error('❌ 缺少环境变量 INSFORGE_PROJECT_URL 或 INSFORGE_API_KEY')
    process.exit(1)
  }

  const insforge = createClient({ baseUrl, anonKey })
  const csvPath = path.join(process.cwd(), 'public', 'enriched_comments.csv')

  console.log(`📂 读取 CSV: ${csvPath}`)
  const csvContent = fs.readFileSync(csvPath, 'utf-8')

  const { data: rows, errors } = Papa.parse(csvContent, {
    header: true,
    skipEmptyLines: true,
  })

  if (errors.length > 0) {
    console.warn(`⚠️  CSV 解析警告：${errors.length} 个错误，继续处理`)
  }

  console.log(`📊 共 ${rows.length} 条记录，开始导入…`)

  // 先清空表
  const { error: delErr } = await insforge.database.from('comments').delete().gte('id', 0)
  if (delErr) {
    console.warn(`⚠️  清空表失败：${delErr.message}`)
  } else {
    console.log('🗑️  已清空旧数据')
  }

  const BATCH = 100
  let success = 0
  let failed = 0

  for (let i = 0; i < rows.length; i += BATCH) {
    const batch = (rows as Record<string, string>[]).slice(i, i + BATCH)

    const records = batch.map((row, batchIdx) => {
      const categories = parseCategories(row.categories)
      return {
        id: i + batchIdx + 1,
        comment: row.comment || null,
        images: parseJsonField(row.images),
        score: row.score ? parseFloat(row.score) : null,
        star: row.score ? parseStar(row.score) : null,
        publish_date: row.publish_date_dt || null,
        room_type: row.room_type || null,
        travel_type: row.travel_type || null,
        useful_count: row.useful_count_num ? parseInt(row.useful_count_num) : null,
        review_count: row.review_count_num ? parseInt(row.review_count_num) : null,
        comment_len: row.comment_len ? parseInt(row.comment_len) : null,
        score_num: row.score_num ? parseFloat(row.score_num) : null,
        review_count_log: row.review_count_log ? parseFloat(row.review_count_log) : null,
        useful_count_log: row.useful_count_log ? parseFloat(row.useful_count_log) : null,
        comment_len_log: row.comment_len_log ? parseFloat(row.comment_len_log) : null,
        bed_type: row.bed_type || null,
        room_level: row.room_level || null,
        quality_score: row.quality_score ? parseInt(row.quality_score) : null,
        keep_for_analysis:
          row.keep_for_analysis === 'True'
            ? true
            : row.keep_for_analysis === 'False'
              ? false
              : null,
        categories: categories,
        category1: categories?.[0] ?? null,
        category2: categories?.[1] ?? null,
        category3: categories?.[2] ?? null,
        category_summaries: parseJsonField(row.category_summaries),
        reverse_queries: parseJsonField(row.reverse_queries),
        cached_tokens: row.cached_tokens ? parseInt(row.cached_tokens) : null,
      }
    })

    const { error } = await insforge.database.from('comments').insert(records)
    if (error) {
      console.error(`\n❌ 批次 ${i / BATCH + 1} 插入失败：${error.message}`)
      failed += batch.length
    } else {
      success += batch.length
      process.stdout.write(`\r✅ 已导入 ${success}/${rows.length} 条…`)
    }
  }

  console.log(`\n\n🎉 导入完成：成功 ${success} 条，失败 ${failed} 条`)

  // 验证
  const { count } = await insforge.database
    .from('comments')
    .select('*', { count: 'exact', head: true })
  console.log(`📋 数据库中共 ${count} 条记录`)
}

main().catch((err) => {
  console.error('❌ 导入脚本异常:', err)
  process.exit(1)
})
