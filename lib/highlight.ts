/**
 * XSS-safe keyword highlighter.
 * Returns an array of {text, highlight} segments for React rendering.
 */
export function splitHighlight(
  text: string,
  keyword: string
): Array<{ text: string; highlight: boolean }> {
  if (!keyword || !keyword.trim()) return [{ text, highlight: false }]

  const escaped = keyword.trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const regex = new RegExp(`(${escaped})`, 'gi')
  const parts = text.split(regex)

  return parts.map((part) => ({
    text: part,
    highlight: regex.test(part),
  }))
}
