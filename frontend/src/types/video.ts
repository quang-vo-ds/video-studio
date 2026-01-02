export interface Video {
  id: string
  name: string
  url: string
  duration?: number
}

export interface UploadProgress {
  status: 'idle' | 'uploading' | 'processing' | 'done' | 'error'
  progress: number
  message?: string
}

