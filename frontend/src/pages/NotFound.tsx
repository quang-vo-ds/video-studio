import { Link } from 'react-router-dom'

export function NotFound() {
  return (
    <div className="h-full flex flex-col items-center justify-center gap-4">
      <h1 className="text-4xl font-bold text-gray-500">404</h1>
      <p className="text-gray-400">Page not found</p>
      <Link to="/" className="text-accent hover:underline">Go home</Link>
    </div>
  )
}

