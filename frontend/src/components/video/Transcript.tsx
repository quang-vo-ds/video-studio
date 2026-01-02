import type { TranscriptSegment } from '@/types/transcript'
import { TimestampBadge } from './TimestampBadge'

interface Props {
  segments: TranscriptSegment[]
  onSeek: (time: number) => void
}

export function Transcript({ segments, onSeek }: Props) {
  if (!segments.length) {
    return <p className="text-gray-500 text-sm p-4">No transcript segments found.</p>
  }

  return (
    <div className="space-y-3 p-4">
      {segments.map((seg) => (
        <div key={seg.id} className="flex gap-3 text-sm">
          <TimestampBadge time={seg.startTime} onClick={() => onSeek(seg.startTime)} />
          <p className="text-gray-300">{seg.text}</p>
        </div>
      ))}
    </div>
  )
}

