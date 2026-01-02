import { useState, type FormEvent } from 'react'
import { Send } from 'lucide-react'

interface Props {
  onSend: (message: string) => void
  disabled?: boolean
}

export function ChatInput({ onSend, disabled }: Props) {
  const [input, setInput] = useState('')

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    if (!input.trim() || disabled) return
    onSend(input.trim())
    setInput('')
  }

  return (
    <form onSubmit={handleSubmit} className="p-4 border-t border-border">
      <div className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about this video..."
          disabled={disabled}
          className="flex-1 bg-bg-hover border border-border rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-accent placeholder:text-gray-500"
        />
        <button
          type="submit"
          disabled={disabled || !input.trim()}
          className="p-2 bg-accent rounded-lg hover:bg-accent-light disabled:opacity-50 disabled:cursor-not-allowed transition"
        >
          <Send size={18} />
        </button>
      </div>
    </form>
  )
}

