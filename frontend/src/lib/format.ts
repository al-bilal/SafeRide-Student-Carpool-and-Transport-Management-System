const rupees = new Intl.NumberFormat('en-PK', { maximumFractionDigits: 2 })

export function money(value: string | undefined): string {
  if (value === undefined) return '-'
  const amount = Number(value)
  const text = Number.isInteger(amount)
    ? rupees.format(amount)
    : amount.toLocaleString('en-PK', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return `Rs. ${text}`
}

/** Parse "YYYY-MM-DD" as a local date (``new Date(string)`` would read it as UTC). */
export function localDate(value: string): Date {
  const [year, month, day] = value.split('-').map(Number)
  return new Date(year, month - 1, day)
}

export function isoDate(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function dayLabel(value: string, today = new Date()): string {
  const date = localDate(value)
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  const offset = Math.round((date.getTime() - start.getTime()) / 86_400_000)
  if (offset === 0) return 'Today'
  if (offset === 1) return 'Tomorrow'
  if (offset === -1) return 'Yesterday'
  return date.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
}

export function timeLabel(value: string): string {
  const [hour, minute] = value.split(':').map(Number)
  const suffix = hour >= 12 ? 'pm' : 'am'
  return `${hour % 12 || 12}:${String(minute).padStart(2, '0')} ${suffix}`
}

export function stamp(value: string): string {
  return new Date(value).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
  })
}

export function plural(count: number, word: string, many = `${word}s`): string {
  return `${count} ${count === 1 ? word : many}`
}
