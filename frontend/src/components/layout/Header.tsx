import { Play } from 'lucide-react'
import { Link } from 'react-router-dom'

export function Header() {
  return (
    <header className="h-14 border-b border-border bg-bg-card flex items-center px-4 gap-3">
      <Link to="/" className="flex items-center gap-2 text-accent font-semibold">
        <Play size={20} fill="currentColor" />
        <span>Video Studio</span>
      </Link>
    </header>
  )
}

