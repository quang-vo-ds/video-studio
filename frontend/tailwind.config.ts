import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: { DEFAULT: '#0a0a0f', card: '#12121a', hover: '#1a1a25' },
        accent: { DEFAULT: '#6366f1', light: '#818cf8' },
        border: '#2a2a3a',
      },
      fontFamily: { sans: ['IBM Plex Sans', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
} satisfies Config

