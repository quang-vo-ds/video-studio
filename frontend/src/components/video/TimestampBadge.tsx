import { formatTime } from '@/utils/time'

interface Props {
  time: number
  onClick?: () => void
}

export function TimestampBadge({ time, onClick }: Props) {
  return (
    <button
      onClick={onClick}
      className="px-2 py-0.5 text-xs font-mono bg-accent/20 text-accent-light rounded hover:bg-accent/30 transition"
    >
      {formatTime(time)}
    </button>
  )
}

