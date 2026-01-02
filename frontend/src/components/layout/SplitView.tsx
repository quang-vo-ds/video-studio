import type { ReactNode } from 'react'

interface Props {
  left: ReactNode
  right: ReactNode
}

export function SplitView({ left, right }: Props) {
  return (
    <div className="h-full flex">
      <div className="flex-1 min-w-0 border-r border-border">{left}</div>
      <div className="w-[400px] flex-shrink-0">{right}</div>
    </div>
  )
}

