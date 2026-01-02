export function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

export function parseTime(time: string): number {
  const [m, s] = time.split(':').map(Number)
  return m * 60 + s
}

