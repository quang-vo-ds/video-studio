import { create } from 'zustand'
import type { Video, UploadProgress } from '@/types/video'

interface VideoState {
  video: Video | null
  currentTime: number
  upload: UploadProgress
  setVideo: (video: Video | null) => void
  setCurrentTime: (time: number) => void
  setUpload: (upload: Partial<UploadProgress>) => void
  reset: () => void
}

export const useVideoStore = create<VideoState>((set) => ({
  video: null,
  currentTime: 0,
  upload: { status: 'idle', progress: 0 },
  setVideo: (video) => set({ video }),
  setCurrentTime: (currentTime) => set({ currentTime }),
  setUpload: (upload) => set((s) => ({ upload: { ...s.upload, ...upload } })),
  reset: () => set({ video: null, currentTime: 0, upload: { status: 'idle', progress: 0 } }),
}))

