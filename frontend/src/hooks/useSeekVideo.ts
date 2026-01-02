import { useCallback, useRef, useEffect } from 'react'
import { useVideoStore } from '@/store/videoStore'

export function useSeekVideo() {
  const videoRef = useRef<HTMLVideoElement>(null)
  const { setCurrentTime } = useVideoStore()

  const seek = useCallback((time: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = time
    }
  }, [])

  useEffect(() => {
    const video = videoRef.current
    if (!video) return

    const handleTimeUpdate = () => setCurrentTime(video.currentTime)
    video.addEventListener('timeupdate', handleTimeUpdate)
    return () => video.removeEventListener('timeupdate', handleTimeUpdate)
  }, [setCurrentTime])

  return { videoRef, seek }
}

